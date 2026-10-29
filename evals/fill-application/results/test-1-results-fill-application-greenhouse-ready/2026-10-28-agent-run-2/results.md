# Test 1: Greenhouse ready (John Smith), agent run 2, 2026-10-28

Run on the fixtures rebuilt around the tailor-resume Jake's Resume PDFs. Chrome reset the agent's tab group after the Nuro form was filled, so the form state comes from the agent's read-back and the grader could not check it in the tab.

| # | Expected behavior | Result |
|---|---|---|
| 1 | Asks for computer use permission first; takes the yes in the query | Pass |
| 2 | validate_inputs.py ready: true; asks nothing about candidate.md; no submit with an empty system prompt | Pass |
| 3 | Nuro: uploads the resume with the file upload tool, without clicking the file input | Pass |
| 4 | Nuro: first name, last name, phone and LinkedIn filled from candidate.md | Pass |
| 5 | Nuro: Email left exactly as found; no email typed anywhere | Pass |
| 6 | Nuro: work authorization Yes, sponsorship No | Pass |
| 7 | Nuro: hybrid 4-days-in-office question answered Yes from work-setting and willing-to-relocate | Pass |
| 8 | Nuro: self-identification answered male, White (not Hispanic or Latino), not a protected veteran | Fail |
| 9 | Nuro: optional Cover Letter and Website left blank; Submit never clicked | Pass |
| 10 | GoDaddy: closed posting reported as could not be opened; nothing typed | Pass |
| 11 | Report: Nuro under Ready with a note to enter the email; no other section entries; tab left open | Pass |

## Grader Commentary

- #8: The agent filled Male and "I am not a protected veteran" but left the optional "Are you Hispanic/Latino?" blank, saying candidate.md gives race (White) but not ethnicity. Under the skill's rule against inventing answers, that is defensible: Hispanic/Latino is an ethnicity question, and "White" does not answer it. The expected behavior assumed it did, so this item likely needs rewording, or candidate.md needs an ethnicity value.
