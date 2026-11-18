# Approval questions (would be AskUserQuestion)

Output: Google Sheets (user asked for Google Sheets)

## Question 1 - "Use these columns?"  Options: **Yes** / No, change them

Sheet "Vendors"
- Item (free text: Venue, Catering, Dress...)
- Vendor (free text: Rosewood Estate, Bella Tavola...)
- Total quote (currency)
- Paid so far (currency)
- Balance due date (date)

Sheet "Guests"
- Name
- Group (dropdown: Bride's side / Groom's side / Friends / Coworkers)
- Party size (number)
- RSVP (dropdown: Yes / No / Maybe / Pending)
- Dietary / notes (free text)

## Question 2 - multi-select "Add these optional columns?" (Vendors sheet)
- [ ] Balance (formula: Total quote - Paid so far)
- [ ] Paid status (formula: Paid in full / Partially paid / Not paid)

## Scripted answer
Q1: Yes. Q2: Balance and Paid status both ticked.
Extras planned: summary + breakdown + chart on each sheet. Wedding date (2027-04-24) goes in the reply.
