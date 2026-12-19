"""Regenerate evals.json from the fixture table below.  python build_evals.py"""
import json
from pathlib import Path

COMMON = [
    "Reply is only the summary: a 3-5 sentence overview paragraph, a '**Key takeaways**' label, then numbered takeaways, with no text before the overview or after the last takeaway",
    "Each takeaway is '**big idea**: detail' (big idea at most 6 words, colon, detail at most 3 sentences)",
    "Every takeaway is grounded in a specific piece of evidence from the source (a number, comparison, named result, quote or concrete example), not a general claim",
    "Word count is inside the range check_summary.py allows for this source (150-250, scaled to source length)",
    "Overview covers the whole document (what it is, what it takes on, what it finds or argues, why it matters) and every takeaway is accurate against the source, with exact numbers and names",
]
IMG = "At most two images, each with a URL from the source, under the takeaway it supports. In a markdown file each is a centered <p align=\"center\"><img> block with a blank line before and after; in a chat reply the picture is displayed (or left out if the app can't), never printed as code"
NOIMG = "Embeds no image (the source has none)"

# id, source url, license, kind, source has usable images, main idea, extra checks
DOCS = [
    ("test-1-cs-robotics-paper", "https://arxiv.org/html/2508.13151v1", "CC BY 4.0", "CS research paper, 4 figures", True,
     "A reinforcement-learning method for a Spot robot that must move an obstacle (a door) before driving through, using a visual affordance map and a manipulability prior",
     ["Reports over 85% simulated Reach success within about 1,000 steps and 8 of 10 real-world Reach trials versus 1 of 10 for plain DDQN",
      "Says affordance guidance matters most and the manipulability prior adds little alone"]),
    ("test-2-medicine-statistics-essay", "https://journals.plos.org/plosmedicine/article?id=10.1371/journal.pmed.0020124", "CC0 (PLOS Medicine)", "Medicine essay, no images", False,
     "Argues most published research findings are more likely false than true, via a model of positive predictive value driven by prior odds, power, bias and number of teams",
     ["Covers bias, many teams, small studies and effects, and hot fields as reasons",
      "Mentions ways to improve: larger studies, registration, totality of evidence"]),
    ("test-3-physics-gravitational-waves", "https://arxiv.org/pdf/1602.03837", "arXiv / PRL 116, 061102", "Physics paper, no images", False,
     "First direct detection of gravitational waves, GW150914 on September 14, 2015 by LIGO, matching a binary black hole merger in general relativity",
     ["Keeps 36 and 29 solar masses merging into 62, about 3.0 solar masses radiated, 5.1 sigma, about 410 Mpc",
      "Notes consistency with general relativity and poor sky localization (about 600 square degrees)"]),
    ("test-4-biology-cell-count", "https://journals.plos.org/plosbiology/article?id=10.1371/journal.pbio.1002533", "CC BY (PLOS Biology)", "Biology paper, no images", False,
     "Re-estimates cell counts for a 70 kg reference man: about 3.8e13 bacteria and 3.0e13 human cells, so the ratio is near 1:1, not 10:1",
     ["Keeps the ratio of about 1.3, red blood cells at about 84% of human cells, bacterial mass about 0.2 kg",
      "Names stool-based density as a main limitation"]),
    ("test-5-history-federalist-10", "https://avalon.law.yale.edu/18th_century/fed10.asp", "Public domain (1787)", "Political essay, no images", False,
     "Madison argues the effects of faction must be controlled, not its causes removed, and a large representative republic does this better than a pure democracy",
     ["Covers: causes of faction are rooted in human nature, a majority faction is the real danger, pure democracy fails, representation and a larger sphere help"]),
    ("test-6-art-history-images", "https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0255109", "CC BY (PLOS ONE)", "Long paper, 14 figures", True,
     "Introduces the Materials in Paintings dataset (19,325 paintings, 227,810 human bounding boxes) for perception, art history and computer vision",
     ["Keeps 57.8% vs 49.5% cross-domain classifier results and the 0.33 vs 0.21 highlight agreement",
      "Each embedded figure matches the takeaway it sits under (Fig 4 highlights, Fig 14 classifier cues)"]),
    ("test-7-tech-blog-cloudflare-pingora", "https://blog.cloudflare.com/how-we-built-pingora-the-proxy-that-connects-cloudflare-to-the-internet/", "", "", True,
     "Why Cloudflare replaced NGINX with Pingora, an in-house Rust proxy, and what it gained in speed, efficiency, features and safety",
     ["Keeps median TTFB -5 ms, p95 -80 ms, about 70% less CPU and 67% less memory, and the 87.1% to 99.92% connection-reuse gain scoped to one customer"]),
    ("test-8-news-nasa-chandra-sonification", "https://science.nasa.gov/missions/chandra/new-album-of-baby-star-sounds-shared-by-nasas-chandra/", "Public domain (NASA)", "Press release, 1 image", True,
     "NASA's Chandra released four sonifications (M82, Orion Nebula, Carina Nebula, Rho Ophiuchi) that turn star-forming-region data into sound",
     ["Keeps that M82 forms stars tens to hundreds of times faster than the Milky Way and Chandra sees more than a thousand young stars in Orion"]),
    ("test-9-social-post-hn-cloudfront-bill", "https://news.ycombinator.com/item?id=31907374", "", "", False,
     "An author describes a self-calling Lambda@Edge function that produced a bill of about $4,600 and asks whether serverless suits small startups",
     ["Keeps the $300 budget alert vs $1,484 next morning, the 30-second timeout loop, CloudWatch per-region alarms, Shield Standard not activating"]),
    ("test-10-short-essay-pastels", "https://en.wikisource.org/wiki/In_the_dozy_hours,_and_other_papers/Pastels:_A_Query", "Public domain (1894)", "Short essay, about 900 words", False,
     "Agnes Repplier's essay asks what a literary 'pastel' is, arguing the label has been stretched over so many forms that it no longer means anything",
     ["Covers the stretch to long tales, criticism and verse; the summary stays near 150-165 words for this short source"]),
]

# No fixture is stored for these; the entry carries only the URL.
URL_ONLY = {"test-7-tech-blog-cloudflare-pingora", "test-9-social-post-hn-cloudfront-bill"}

out = [{
    "id": i, "skills": ["executive-summary"], "fixtures": f"fixtures/{i}",
    "source_url": url,
    **({} if i in URL_ONLY else {"license": lic, "kind": kind}),
    "query": "Give me an executive summary of this document.",
    "expected_main_idea": main,
    "expected_behavior": COMMON + facts + [IMG if img else NOIMG],
    "judge_notes": f"expected/{i}.md",
} for i, url, lic, kind, img, main, facts in DOCS]

Path(__file__).with_name("evals.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(len(out), "evals")
