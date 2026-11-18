# executive-summary eval results

Run: a Haiku subagent per fixture followed SKILL.md; `check_summary.py` checked the form; a Sonnet judge per fixture wrote `expected/<id>.md` blind from the source, then reviewed the summary against it.

| Eval | Form check | Content judge | Notes |
|---|---|---|---|
| test-1 cs robotics paper | PASS | PASS | "more than three times" ties to convergence (about 4000 steps), not the 1,000-step mark; door "swings back" vs source "returns" |
| test-2 medicine essay | PASS | PASS | no numbers; "favor large studies" drops the source's caveats |
| test-3 physics paper | PASS | PASS | "within the age of the universe" for "within a Hubble time" |
| test-4 biology paper | PASS | PASS | nothing wrong; overview leaves the 1:1 conclusion to takeaway 3 |
| test-5 Federalist 10 | PASS | PASS | thin on legislators-as-judges |
| test-6 art history, images | PASS | PASS | Fig 4 and Fig 14 both match their takeaways |
| test-7 Cloudflare blog | PASS (warn: no image) | PASS | judge: omitting the images is fine |
| test-8 NASA press release | PASS | PASS | takeaway 2 generalizes M82's sound mapping to the album |
| test-9 HN post | PASS | PASS | "24 hours before he could stop it" slightly loose |
| test-10 short essay | PASS | PASS | flattens the source's irony in takeaway 3 |

Harness note: subagents were not allowed to write `results/<id>/summary.md`, so each summary was copied from the run's `draft.md`, which matched the final reply.
