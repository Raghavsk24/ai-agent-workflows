"""Score eligible jobs 0-100 by how much of the posting's skill list the master resume covers.

Usage:
    python scripts/find_jobs/score_match.py [--backend auto|wordllama|lexical] [--job <id>]

Algorithm (also documented in references/find-jobs.md):
  1. Collect every skill and qualification from the posting's skill, required and preferred lines into one
     de-duplicated array, capped at 100 items. A line that lists things ("Experience with Python, SQL and
     Docker") becomes one item per skill; any other line ("strong communication skills") stays whole as a
     qualification. Eligibility statements (age, graduation dates, work authorization) are skipped.
  2. Score each item 0-1 against the resume: 1.0 when the skill appears on the resume, otherwise the
     embedding or word-overlap similarity to the resume's lines and skills, rescaled so unrelated is 0 and a
     close match is 1.
  3. Sum the item scores and normalize to 100: score = round(sum / number of items x 100).
     There is no bonus for target roles, companies or pay, so the score measures resume fit only.
"""
from __future__ import annotations

import argparse
import math
import re
import shutil
from collections import Counter
from pathlib import Path

from common import (
    RESUME_PATH,
    add_step,
    extract_resume_text,
    load_log,
    now_iso,
    resume_chunks,
    save_log,
    set_status,
    setup_stdout,
    split_sections,
)

MAX_SKILLS = 100          # cap on the skill array per posting
PHRASE_MAX_CHARS = 120    # qualification phrases are trimmed to this length in the array
WEAK_MATCH = 0.3          # items scoring below this are listed as missing in the log

# Rescaling ranges map raw similarity to 0..1. Calibrated on paired examples: unrelated text lands at or
# below the bottom of the range, a paraphrase or same-area skill at or above the top.
RANGES = {
    "wordllama_skill": (0.20, 0.55),
    "wordllama_phrase": (0.10, 0.50),
    "lexical": (0.05, 0.40),
}

STOP = set("""a an and are as at be by for from has have in is it of on or our the to with you your we will
this that their they who what when where which while into across within using use used able strong
experience experienced knowledge familiarity familiar proficiency proficient skills skill ability work
working understanding including include etc plus preferred required minimum basic qualifications""".split())
# Lead-ins and trailers around a list of skills: "Experience with X, Y and Z is a plus" -> "X, Y and Z".
LEAD_IN = re.compile(
    r"^(?:(?:technical |required |preferred )?(?:skills|tools|technologies|languages|tech stack)\s*:|"
    r"(?:(?:hands-on|strong|solid|working|basic|some|prior|demonstrated)\s+)?"
    r"(?:experience|familiarity|proficiency|knowledge|expertise|understanding|skills?|background|exposure|fluency|comfort)"
    r"\s+(?:with|in|of|using|to)|(?:proficient|familiar|fluent|comfortable)\s+(?:with|in))\s+", re.I)
TRAILER = re.compile(r"\s*,?\s*(?:(?:is|are)\s+)?(?:a\s+(?:big\s+)?plus|preferred|required|desired|a bonus|nice to have)\s*\.?$", re.I)
# A slash splits "AI/ML" but not one between single letters ("A/B testing").
LIST_SPLIT = re.compile(r"\s*(?:,|;|(?<!\b\w)/|/(?!\w\b)|\(|\)|\bsuch as\b|\be\.g\.,?|\bincluding\b|\band\b|\bor\b|&)\s*", re.I)
# Text before a colon that introduces a list: "...at least one of the following: Go, Java".
LIST_INTRO = re.compile(r"\b(following|skills?|languages?|tools?|technolog\w*|frameworks?|such as|including|experience|proficien\w*|knowledge)\b", re.I)
SKILL_MAX_WORDS = 4       # list pieces longer than this are sentences, so the line stays a qualification
# Bullets that state eligibility (age, dates, authorization) rather than skills. check_eligibility.py handles them.
ELIGIBILITY_ONLY = re.compile(
    r"\b(years old|years of age|degree conferral|conferral date|graduat\w*\s+(date|between|in|by)|graduat\w*[^.]{0,40}20\d\d|remaining after|"
    r"authori[sz]ed to work|work authori[sz]ation|sponsor\w*|citizen\w*|permanent resident|reside|live in|itar|security clearance|"
    r"\bgpa\b|equal (employment )?opportunity|discriminat\w*|hours per week|relocat\w*|background check|drug (test|screen)|"
    r"commit to (a|the)|internship (start|end) date|available to start|(start|end) date|pursuing|enrolled|educational requirements|"
    r"(?:19|20)\d\d)\b", re.I)


def rescale(value: float, lo: float, hi: float) -> float:
    return max(0.0, min(1.0, (value - lo) / (hi - lo)))


# ---------------------------------------------------------------------------
# Similarity backends
# ---------------------------------------------------------------------------

class Lexical:
    """TF-IDF cosine over stemmed words and bigrams: the fallback when wordllama is not installed."""

    name = "lexical"

    def __init__(self, corpus: list[str]):
        docs = [self._tokens(t) for t in corpus]
        df = Counter(tok for d in docs for tok in set(d))
        n = len(docs) or 1
        self.idf = {tok: math.log((n + 1) / (c + 1)) + 1 for tok, c in df.items()}
        self.cache: dict[str, dict[str, float]] = {}

    @staticmethod
    def _stem(w: str) -> str:
        for suf in ("ization", "ations", "ation", "ments", "ment", "ings", "ing", "ies", "ed", "es", "s"):
            if len(w) > len(suf) + 3 and w.endswith(suf):
                return w[: -len(suf)]
        return w

    def _tokens(self, text: str) -> list[str]:
        words = [self._stem(w) for w in re.findall(r"[a-z0-9+#]+", text.lower()) if w not in STOP]
        return words + [f"{a}_{b}" for a, b in zip(words, words[1:])]

    def vec(self, text: str) -> dict[str, float]:
        if text not in self.cache:
            counts = Counter(self._tokens(text))
            v = {t: c * self.idf.get(t, 1.0) for t, c in counts.items()}
            norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
            self.cache[text] = {t: x / norm for t, x in v.items()}
        return self.cache[text]

    def sim(self, a: str, b: str) -> float:
        va, vb = self.vec(a), self.vec(b)
        if len(va) > len(vb):
            va, vb = vb, va
        return sum(x * vb.get(t, 0.0) for t, x in va.items())


class WordLlamaBackend:
    """Static LLM-derived embeddings that ship inside the wordllama wheel, so no model download is needed."""

    name = "wordllama"

    def __init__(self):
        import wordllama
        from wordllama import WordLlama

        # wordllama 0.4 looks for its bundled tokenizer under tokenizer/ but ships it under tokenizers/.
        # Copying it into the cache lets it load offline, where Hugging Face is unreachable.
        try:
            bundled = Path(wordllama.__file__).parent / "tokenizers" / "l2_supercat_tokenizer_config.json"
            target = WordLlama.get_file_path("tokenizer", None) / bundled.name
            if bundled.exists() and not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(bundled, target)
            self.model = WordLlama.load(disable_download=True)
        except Exception:
            self.model = WordLlama.load()
        self.cache: dict[str, object] = {}

    def embed(self, texts: list[str]):
        import numpy as np

        missing = [t for t in texts if t not in self.cache]
        if missing:
            vecs = self.model.embed(missing, norm=True)
            for t, v in zip(missing, vecs):
                self.cache[t] = np.asarray(v, dtype="float32")
        return np.stack([self.cache[t] for t in texts])

    def best(self, query: str, pool: list[str]) -> tuple[float, int]:
        if not pool:
            return 0.0, -1
        q = self.embed([query])[0]
        m = self.embed(pool)
        sims = m @ q
        idx = int(sims.argmax())
        return float(sims[idx]), idx


def load_semantic(choice: str):
    if choice == "lexical":
        return None, "lexical backend requested"
    try:
        return WordLlamaBackend(), ""
    except Exception as exc:
        if choice == "wordllama":
            raise SystemExit(f"wordllama backend failed to load: {exc}. Install it with: pip install wordllama")
        return None, f"wordllama unavailable ({type(exc).__name__}); using lexical matching only. pip install wordllama to enable semantic search."


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------

def split_skills(bullet: str) -> list[str]:
    """Skills a bullet lists, or [] when it is a sentence rather than a list."""
    text = TRAILER.sub("", bullet.strip().rstrip("."))
    stripped = LEAD_IN.sub("", text)
    if stripped == text and ":" in text:
        head, tail = text.rsplit(":", 1)
        if LIST_INTRO.search(head.split(". ")[-1]):  # only the sentence the colon ends
            stripped = tail  # "...at least one of the following: Go, Java" -> "Go, Java"
    pieces = [p.strip(" .:-") for p in LIST_SPLIT.split(stripped)]
    pieces = [p for p in pieces if p and p.lower() not in ("etc", "other", "others", "similar")]
    if not pieces or any(len(p.split()) > SKILL_MAX_WORDS for p in pieces):
        return []
    if stripped == text and len(pieces) < 3:
        return []  # with no lead-in, two short pieces are usually a sentence ("Show strong written and verbal skills")
    return pieces


def extract_skills(sections: dict) -> tuple[list[dict], list[str]]:
    """One de-duplicated array of skills and qualifications (required first), capped at MAX_SKILLS."""
    items: list[dict] = []
    seen: set[str] = set()
    skipped: list[str] = []
    for section in ("required", "preferred"):
        for bullet in sections[section]:
            if ELIGIBILITY_ONLY.search(bullet):
                skipped.append(bullet)
                continue
            skills = split_skills(bullet)
            if skills:
                found = [(s, "skill") for s in skills]
            else:
                phrase = bullet if len(bullet) <= PHRASE_MAX_CHARS else bullet[: PHRASE_MAX_CHARS - 3] + "..."
                found = [(phrase, "qualification")]
            for skill, kind in found:
                if skill.lower() not in seen:
                    seen.add(skill.lower())
                    items.append({"skill": skill, "kind": kind, "section": section, "source": bullet})
    return items[:MAX_SKILLS], skipped


def on_resume(skill: str, resume_text: str) -> bool:
    """Whole-word match; one- and two-letter skills (C, R, Go) must match case too."""
    body = re.escape(skill).replace(r"\ ", r"[\s-]?")
    flags = 0 if len(skill) <= 2 else re.I
    return bool(re.search(r"(?<![\w+#])" + body + r"(?![\w+#])", resume_text, flags))


def resume_skills(chunks: list[str]) -> list[str]:
    """Short items from the resume's list lines ("Languages: Python, Java, C++")."""
    out: list[str] = []
    for chunk in chunks:
        for piece in re.split(r"\s*[,;|•·]\s*", re.sub(r"^[^:]{1,30}:\s*", "", chunk)):
            if piece and len(piece.split()) <= SKILL_MAX_WORDS and piece not in out:
                out.append(piece)
    return out


class Matcher:
    def __init__(self, resume_text: str, semantic, lexical: Lexical):
        self.resume_text = resume_text
        self.chunks = resume_chunks(resume_text)
        self.resume_skills = resume_skills(self.chunks)
        self.semantic = semantic
        self.lexical = lexical

    def _semantic(self, text: str, kind: str) -> dict:
        """Best similarity of text to any resume line or resume skill, rescaled to 0..1."""
        # Phrases compare against resume lines; single skills also compare against the resume's skill list.
        pool = self.chunks if kind == "qualification" else self.chunks + self.resume_skills
        best = {"score": 0.0, "method": "none", "resume_evidence": None}
        if pool:
            lex = [self.lexical.sim(text, c) for c in pool]
            i = max(range(len(lex)), key=lex.__getitem__)
            best = {"score": rescale(lex[i], *RANGES["lexical"]), "method": "lexical", "resume_evidence": pool[i], "raw": round(lex[i], 3)}
            if self.semantic is not None:
                sim, j = self.semantic.best(text, pool)
                rng = RANGES["wordllama_phrase"] if kind == "qualification" else RANGES["wordllama_skill"]
                emb = rescale(sim, *rng)
                if emb > best["score"]:
                    best = {"score": emb, "method": "wordllama", "resume_evidence": pool[j], "raw": round(sim, 3)}
        best["score"] = round(best["score"], 3)
        return best

    def score_item(self, item: dict) -> dict:
        skill, kind = item["skill"], item["kind"]
        if kind == "skill" and on_resume(skill, self.resume_text):
            return {**item, "score": 1.0, "method": "on resume", "resume_evidence": skill}
        return {**item, **self._semantic(skill, kind)}


def score_job(job: dict, matcher: Matcher) -> dict:
    text = job["posting"]["text"]
    sections = split_sections(text)
    items, skipped = extract_skills(sections)
    scored = [matcher.score_item(i) for i in items]
    total = sum(i["score"] for i in scored)
    exact = 100 * total / len(scored) if scored else 0.0
    return {
        "score": round(exact),
        "exact_score": round(exact, 1),
        "points": round(total, 2),
        "skill_count": len(scored),
        "normalizer": round(100 / len(scored), 3) if scored else None,
        "low_confidence_parse": sections["fallback"] or not scored,
        "missing_terms": [i["skill"] for i in scored if i["score"] < WEAK_MATCH and i["kind"] != "qualification"],
        "eligibility_bullets_skipped": skipped,
        "skills": scored,
        "computed_at": now_iso(),
    }


def main() -> None:
    setup_stdout()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--backend", choices=["auto", "wordllama", "lexical"], default="auto")
    parser.add_argument("--job")
    args = parser.parse_args()

    log = load_log()

    resume_text, method = extract_resume_text(RESUME_PATH)
    if not resume_text:
        raise SystemExit("Could not extract text from the master resume. Run scripts/find_jobs/validate_inputs.py.")
    jobs = [j for j in log["jobs"].values() if (j["id"] == args.job if args.job else j["status"] == "eligible")]
    if not jobs:
        print("No eligible jobs to score.")
        add_step(log, "score_match", scored=0)
        save_log(log)
        return

    corpus = resume_chunks(resume_text)
    for job in jobs:
        sec = split_sections(job["posting"]["text"])
        corpus += [i["skill"] for i in extract_skills(sec)[0]]
    lexical = Lexical(corpus)
    semantic, note = load_semantic(args.backend)
    matcher = Matcher(resume_text, semantic, lexical)
    backend = "wordllama + lexical" if semantic else "lexical"

    results = []
    for job in jobs:
        match = score_job(job, matcher)
        match["backend"] = backend
        job["match"] = match
        set_status(job, "scored", f"score {match['score']}")
        results.append(job)
    results.sort(key=lambda j: -j["match"]["score"])
    add_step(log, "score_match", backend=backend, backend_note=note, resume_extraction=method,
             resume_skills=matcher.resume_skills, scores={j["id"]: j["match"]["score"] for j in results})
    save_log(log)

    print(f"Scored {len(results)} jobs with {backend} matching." + (f" Note: {note}" if note else ""))
    for job in results:
        m = job["match"]
        flag = " (weak parse)" if m["low_confidence_parse"] else ""
        missing = ", ".join(m["missing_terms"][:4])
        print(f"  {m['score']:>3}  ({m['points']}/{m['skill_count']} skills)  {job['id']}  {job['company'][:24]:24}  {job['role'][:50]:50}{flag}" + (f"  missing: {missing}" if missing else ""))


if __name__ == "__main__":
    main()
