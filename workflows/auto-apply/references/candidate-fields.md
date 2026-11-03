# candidate.md fields

Read this file when filling in `candidate.md` with the user, when explaining a validation error, or when deciding a `needs_review` job.

## Contents

- File format
- Field reference
- Filling the file in with the user
- How each field decides eligibility
- Example of a valid file
- Allowed values for every field

## File format

`inputs/candidate.md` ships as a template: field names, `=`, and for enum fields the allowed options after the `=`. The user replaces the template values with their own in the same file.

- One `field = value` line per field, with the field names exactly as in `candidate.md`.
- Enum fields take exactly one option. Delete the other options.
- Fields that allow several values (`citizen`, `location`, `job-lists`) separate them with semicolons.
- `job-lists` is the only field that may stay blank.

## Field reference

| Field | Allowed values | Validation |
|---|---|---|
| `age` | Whole number | 14 to 100 |
| `job-type` | `internship`, `part-time`, `full-time` | One option |
| `education` | `high school`, `bachelors`, `masters`, `PhD` | One option: the level the user is in now, or the last one completed if not studying |
| `industry` | Free text, such as `software, robotics` or `green tech` | Required, short phrase |
| `gender` | Free text, or `prefer not to say` | Required |
| `race` | Free text, or `prefer not to say` | Required |
| `citizen` | Up to 3 countries | Country names, semicolon-separated. The agent checks they are real |
| `US visa status` | `US citizen`, `US permanent resident`, `H1B visa`, `F1 visa` | One option. Must be `US citizen` if `citizen` lists the United States, and the reverse |
| `veteran` | `yes`, `no` | One option |
| `location` | Up to 3 places, each `City, State, Country` | Exactly three comma-separated parts per place, separated by semicolons. The agent checks they are real places |
| `work-setting` | `online`, `in-person`, `both` | One option |
| `job-lists` | Full `https://` links to job lists or career pages | Optional. Blank means the agent runs a web search |

Near misses such as `remote`, `Bachelor's`, or `F1` are accepted with a warning that names the exact value to write. Tell the user once and offer to correct the file.

## Filling the file in with the user

Ask for every field in one message, grouped so it reads quickly, and offer `prefer not to say` for gender and race. Explain in one sentence why those two are asked: some internships and fellowships are open only to specific groups, and the workflow uses the answer only to skip postings the user cannot apply to and to fill voluntary self-identification forms. Then write `inputs/candidate.md` and run `python scripts/workspace.py check` until the candidate status is `ok`.

For `job-lists`, suggest sources that fit the user's job type. Company career boards on Greenhouse, Lever, Ashby or Workday, and GitHub job lists published as README tables, work best because the scripts read them directly. Ask the user which lists they already follow; do not pick lists for them. Lists that load in the browser, such as embedded Airtable tables, have to be read by the agent by hand, which is slower. LinkedIn, Indeed, and Handshake need a login, so they only work when the agent has a signed-in browser or a job-search connector.

## How each field decides eligibility

`check_eligibility.py` applies these rules. A rule only fires on requirements; anything listed under preferred qualifications never makes a job ineligible.

- **age**: Ineligible when the posting sets a minimum age above the user's age ("must be 18 or older").
- **job-type**: Ineligible when the posting is a different type. Internship titles (intern, co-op, apprentice) are internships. Part-time internships pass for `part-time`.
- **education**: Levels rank high school < bachelors < masters < PhD. Ineligible when the posting requires a level above the user's. When a posting accepts several levels ("BS, MS, or PhD"), the lowest one counts. "Or equivalent experience" waives the rule. A title limited to a higher level ("Master's Data Science Internship") makes the job ineligible too; the agent marks these right after `queue`.
- **industry**: Never makes a job ineligible or sends it to review. `queue` ranks listings that name the industry higher. Narrower targets belong in `inputs/system-instructions.md`.
- **gender** and **race**: Only a posting that restricts eligibility to a group triggers these ("open only to students who identify as women"). Equal-opportunity boilerplate and "we encourage X to apply" never do. Explicit restrictions the user is outside of are ineligible. Softer wording ("designed for") and users who chose `prefer not to say` go to review.
- **citizen**: A US citizenship or security clearance requirement is ineligible for non-US citizens. Any other country's citizenship requirement passes when it matches the user's countries and otherwise goes to review.
- **US visa status**:
  - US citizenship required or clearance: only `US citizen` passes.
  - US persons, ITAR, export control, "citizens or permanent residents": `US citizen` and `US permanent resident` pass.
  - "Will not sponsor": `H1B visa` is ineligible because a transfer needs sponsorship. `F1 visa` goes to review because CPT or OPT may still allow the internship.
  - "Will not sponsor now or in the future": `F1 visa` and `H1B visa` are both ineligible.
- **veteran**: Ineligible only for postings limited to veterans or transitioning service members (SkillBridge) when the user answered `no`.
- **location**: Passes when a posting's residency rule ("must reside in Texas") names one of the user's cities, states or countries. Any other residency rule, and "within commuting distance", goes to review.
- **work-country**: Ineligible when every listed location names a country outside `citizen`. A place with no recognized country passes, so when a posting names a foreign city without its country, decide it yourself. If `inputs/system-instructions.md` says the user can work in that country, overturn the fail.
- **work-setting**: `online` users are ineligible for on-site or hybrid roles. `in-person` users are ineligible for remote-only roles. `both` always passes.
- **graduation** (from `graduation-date` in `candidate.md`, or Additional User Information in `inputs/system-instructions.md`): A posting's graduation window ("between December 2027 and June 2028") is checked automatically when the user's graduation date is known. Class-standing limits ("rising seniors only") go to review.

### Deciding review items

Read the evidence the script printed, and open the posting text in the log when the evidence is not enough. Decide with a one-sentence reason the user would accept:

- Citizenship or location: eligible when the place the posting names includes one of the user's (Texas includes Austin, TX; Canadian means Canada). For a job outside the US, ignore US visa rules unless the posting applies them.
- F1 with "will not sponsor": eligible unless the posting rules out CPT/OPT or future sponsorship.
- Graduation or class standing: compare with Additional User Information. If it has no graduation date or class, mark eligible and say the date could not be checked.
- Group restriction with `prefer not to say`: ineligible, with the reason "posting is limited to <group>; profile does not confirm membership".
- Custom Instructions filters (for example "skip defense contractors") are applied here as `ineligible` decisions with the instruction quoted as the reason.

## Example of a valid file

```
age = 19
job-type = internship
education = bachelors
industry = software, robotics
gender = prefer not to say
race = prefer not to say
citizen = United States
US visa status = US citizen
veteran = no
location = Chicago, IL, USA; Austin, TX, USA
work-setting = both
job-lists = https://github.com/example/internships-2027; https://jobs.lever.co/example
```

## Allowed values for every field

| Field | Allowed values |
|---|---|
| `age` | Whole number, 14 to 100 |
| `job-type` | `internship`, `part-time`, `full-time` |
| `education` | `high school`, `bachelors`, `masters`, `PhD` |
| `industry`, `gender`, `race` | Short free text; `prefer not to say` for gender and race |
| `citizen` | Up to 3 countries, separated by semicolons |
| `US visa status` | `US citizen`, `US permanent resident`, `H1B visa`, `F1 visa`. Must be `US citizen` exactly when `citizen` lists the United States |
| `veteran` | `yes`, `no` |
| `location` | Up to 3 places, each `City, State, Country`, separated by semicolons |
| `work-setting` | `online`, `in-person`, `both` |
| `job-lists` | Optional. `https://` links step 3 reads |
| `first-name`, `last-name`, `school`, `degree`, `major` | Free text, required |
| `preferred-name`, `address` | Free text, optional |
| `email` | Optional. A full address such as `you@school.edu`. Typed only into an application's contact field, never to sign in |
| `phone` | 7 to 15 digits, with optional `+`, spaces, dashes or parentheses |
| `gpa` | Optional number such as `3.85` |
| `graduation-date` | `MM/YYYY` |
| `linkedin`, `github`, `website` | Optional full `https://` links |
| `work-authorization-US`, `sponsorship-now`, `sponsorship-future` | `yes`, `no`. A US citizen or permanent resident must have `yes`, `no`, `no` |
| `disability` | `yes`, `no`, `prefer not to say` |
| `hispanic-latino` | `yes`, `no`, `prefer not to say` |
| `willing-to-relocate` | Optional. `yes`, `no` |

Enum fields take exactly one option; delete the others.
| `how-did-you-hear`, `start-date`, `salary-expectation` | Optional free text, used exactly as written. Blank leaves the question unanswered |
| `sms-consent` | Optional. `yes`, `no`. Answers "may we text you?" questions and SMS opt-in boxes |
