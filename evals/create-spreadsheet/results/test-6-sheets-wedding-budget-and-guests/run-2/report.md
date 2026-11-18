# test-6-sheets-wedding-budget-and-guests - run 2 agent report

(The agent returned this as text; saved here condensed. Run 2 used the skill after the first round of fixes.)

- https://docs.google.com/spreadsheets/d/1B58a-DqS3EBpKCYKeqEkUnk5B7dXUtRS6bVntjUXkS0/edit
- Vendors: 15 rows, Balance and Paid status formulas, summary ($32,480 quoted, $14,020 paid, $18,460 balance), status breakdown, column chart. Guests: 30 rows, Group and RSVP dropdowns, summary (30 invitations, 49 guests), RSVP breakdown, column chart. Wedding date reported in the reply, not stored.
- The run was cut off once by an API rate limit and resumed; no duplicate sheet was created. The agent did not re-read the Guests conditional rules and chart in full after the retry.
- Gaps: nothing to chart when the only dropdown is computed or open-ended; a non-strict dropdown over a formula cell is awkward; "Category - Name" splitting; border color unspecified.
