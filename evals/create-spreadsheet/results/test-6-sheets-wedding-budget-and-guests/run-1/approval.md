# Approval question (would be sent via AskUserQuestion)

Your pasted data has two separate tables, so I would build two sheets: **Vendors** and **Guests**.

## Q1 (Yes / No): Use these columns for the Vendors sheet?

Item | Vendor | Total Quote | Amount Paid | Balance Due Date

Options: **Yes** / **No, change them**

## Q2 (Yes / No): Use these columns for the Guests sheet?

Name | Group | Party Size | RSVP | Dietary / Notes

Options: **Yes** / **No, change them**

## Q3 (multi-select, unsure columns, Vendors sheet): Add any of these?

- Balance (Total Quote minus Amount Paid, calculated)
- Paid status (Paid in full / Partially paid / Not paid)
- Notes

(Group and RSVP become dropdowns with colors on Guests; Paid status would be a colored dropdown on Vendors.)

## SCRIPTED ANSWER treated as the user's reply

Q1 Yes. Q2 Yes. Q3: Balance and Paid status ticked (Notes not ticked).

Final Vendors columns: Item | Vendor | Total Quote | Amount Paid | Balance | Balance Due Date | Paid Status
Final Guests columns: Name | Group | Party Size | RSVP | Dietary / Notes
