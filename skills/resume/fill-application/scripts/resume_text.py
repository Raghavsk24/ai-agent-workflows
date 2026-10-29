"""Print the resume as plain text, with each bullet on one line starting with "- ".

Application sites that parse the resume often break descriptions (wrapped lines, stray symbols), so the
agent compares what the site filled in against this text and pastes these bullets in to fix it.

Usage:
    python scripts/resume_text.py [resume.pdf]

With no argument it reads inputs/candidate-resume.pdf; pass a row's tailored resume path to read that one.

A bullet that wraps onto several lines in the PDF is joined back into one line: a following line counts as
a continuation when it starts to the right of the bullet glyph, where headings and new entries never start.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

RESUME_PATH = Path(__file__).resolve().parent.parent / "inputs" / "candidate-resume.pdf"
BULLETS = "•·▪●◦‣⁃∙■□►▸–-*"
INDENT_TOLERANCE = 3.0  # points; wrapped bullet lines start within ~1pt of the bullet text in exported PDFs


def lines(path: Path):
    """(x of the line's first character, text) for every text line, top to bottom."""
    import pymupdf

    with pymupdf.open(str(path)) as doc:
        for page in doc:
            # expand ligatures (ﬂ, ﬃ) to plain letters, so pasted bullets match what the user typed
            flags = pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_LIGATURES
            for block in page.get_text("dict", flags=flags)["blocks"]:
                for line in block.get("lines", []):
                    spans = [s for s in line["spans"] if s["text"].strip()]
                    if spans:
                        text = re.sub(r"\s+", " ", "".join(s["text"] for s in line["spans"])).strip()
                        yield spans[0]["bbox"][0], text


def main() -> None:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else RESUME_PATH
    if not path.exists():
        raise SystemExit(f"{path} is missing. Run scripts/validate_inputs.py first.")
    out: list[str] = []
    glyph_x = None    # x of the current bullet's glyph; None when not inside a bullet
    pending = None    # x of a line that held only a bullet glyph, so the next line is that bullet's text
    for x0, text in lines(path):
        if len(text) == 1 and text in BULLETS:
            pending = x0
            continue
        if pending is not None or (text[0] in BULLETS and text[1:2] == " "):
            out.append("- " + (text if pending is not None else text[2:].strip()))
            glyph_x = x0 if pending is None else pending
            pending = None
            continue
        if glyph_x is not None and x0 > glyph_x + INDENT_TOLERANCE:  # wrapped text sits right of the glyph
            out[-1] += " " + text
            continue
        glyph_x = None
        out.append(text)
    print("\n".join(out))


if __name__ == "__main__":
    main()
