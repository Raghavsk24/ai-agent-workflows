# README examples

This `.md` file includes examples that passed `check_readme.py`. Use the examples as reference when creating a readme for a different project. 

## Contents

- [Full README, steps format (Chronos)](#full-readme-steps-format-chronos)
- [How it Works, sections format (Citation Chain)](#how-it-works-sections-format-citation-chain)
- [Project images in the intro](#project-images-in-the-intro)
- [System Overview](#system-overview)
- [Repository Layout (Citation Chain)](#repository-layout-citation-chain)

## Full README, steps format (Chronos)

The scheduling algorithm runs in a fixed order, so How it Works uses steps. The intro describes the product without naming a framework, the award is the bold last sentence, and Getting Started splits commands by OS only where they differ. The Tech Stack holds the 16 technologies the code really uses: React Hook Form and Zod sit in `package.json` but are never imported, so they get no badge.

````markdown
# Chronos

Chronos finds a meeting time that works for every person in a group, then books it. A host creates a lobby, invites the people who need to meet, and runs scheduling for a meeting. Chronos reads each member's calendar availability and work hours across the next month and returns the five best open slots. When the host picks one, the meeting lands on every member's calendar and everyone gets a confirmation email. Chronos won the **2025 Congressional App Challenge**.

- **Live App:** https://usechronos.live

## Tech Stack

<div align="center">

![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB) ![TypeScript](https://img.shields.io/badge/TypeScript-007ACC?style=for-the-badge&logo=typescript&logoColor=white) ![Vite](https://img.shields.io/badge/Vite-B73BFE?style=for-the-badge&logo=vite&logoColor=FFD62E) ![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-38B2AC?style=for-the-badge&logo=tailwind-css&logoColor=white)

![shadcn/ui](https://img.shields.io/badge/shadcn%2Fui-000000?style=for-the-badge&logo=shadcnui&logoColor=white) ![React Router](https://img.shields.io/badge/React_Router-CA4245?style=for-the-badge&logo=react-router&logoColor=white) ![Sentry](https://img.shields.io/badge/Sentry-black?style=for-the-badge&logo=Sentry&logoColor=#362D59) ![Node.js](https://img.shields.io/badge/Node%20js-339933?style=for-the-badge&logo=nodedotjs&logoColor=white)

![Python](https://img.shields.io/badge/Python-FFD43B?style=for-the-badge&logo=python&logoColor=blue) ![Firebase](https://img.shields.io/badge/firebase-ffca28?style=for-the-badge&logo=firebase&logoColor=black) ![Google Cloud](https://img.shields.io/badge/Google_Cloud-4285F4?style=for-the-badge&logo=google-cloud&logoColor=white) ![PyTest](https://img.shields.io/badge/PyTest-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)

![npm](https://img.shields.io/badge/npm-CB3837?style=for-the-badge&logo=npm&logoColor=white) ![ESLint](https://img.shields.io/badge/eslint-3A33D1?style=for-the-badge&logo=eslint&logoColor=white) ![Git](https://img.shields.io/badge/GIT-E44C30?style=for-the-badge&logo=git&logoColor=white) ![GitHub](https://img.shields.io/badge/GitHub-100000?style=for-the-badge&logo=github&logoColor=white)

</div>

## System Overview

```
 React + Vite web app  (Firebase Hosting)
 lobbies · meetings · calendar · settings
        │                        │
        │ Firebase Auth +        │ httpsCallable
        │ Firestore SDK          ▼
        │       ┌────────────────────────────────────────────────────┐
        │       │  Cloud Functions  (Python 3.11)                    │
        │       │    schedule_meeting ──► top 5 slots (algorithm.py) │
        │       │    book_meeting     ──► events + confirmation mail │
        │       │    cancel_booking   ──► removes events, notifies   │
        │       └────────────────────────────────────────────────────┘
        ▼               │                  │                   │
   Firestore ◄──────────┘                  ▼                   ▼
   users · lobbies · meetings    Google Calendar API       Resend API
                                 FreeBusy + events         booking emails
```

## Repository Layout

```
Chronos/
├── functions/            <- Python Cloud Functions for the backend
│   ├── scheduling/       <- Slot search and scoring algorithm, tests
│   ├── main.py           <- Callable functions for scheduling and booking
│   └── requirements.txt  <- Python dependencies for the functions
├── public/               <- Static icons and the logo
├── src/                  <- React and TypeScript frontend code
│   ├── assets/           <- Images bundled into the app
│   ├── components/       <- Shared layout, modals, and profile panel
│   │   ├── marketing/    <- Navigation and footer for marketing pages
│   │   └── ui/           <- shadcn/ui buttons, dialogs, and inputs
│   ├── lib/              <- Firebase setup and Calendar OAuth helpers
│   ├── pages/            <- Landing, login, onboarding, and join pages
│   │   └── app/          <- Dashboard, lobbies, meetings, calendar, settings
│   └── store/            <- Zustand store for auth state
├── firebase.json         <- Hosting, Functions, and Firestore configuration
├── firestore.rules       <- Security rules for Firestore data
└── package.json          <- Frontend dependencies and npm scripts
```

## How it Works

The scheduling logic lives in `functions/scheduling/algorithm.py` and runs inside the `schedule_meeting` Cloud Function.

### Step 1: Collect availability

When the host runs scheduling, `schedule_meeting` loads the meeting and each member's settings from Firestore. For every member it refreshes their Google OAuth token if it has expired, then calls the Google Calendar FreeBusy API for busy intervals from one hour from now to one month out. Members whose calendar can't be reached are left out, and the host gets a warning that names them.

### Step 2: Compute the shared work window

Each member stores work hours, a timezone, and work days (9:00 to 17:00, Monday to Friday by default). For every day in the search range, the algorithm:

- Keeps the day only if it is a work day for every member
- Converts each member's work hours to UTC using their timezone
- Takes the **latest start** and the **earliest end** as the shared window, and stops with an error if no day's window fits the meeting

### Step 3: Find candidate slots

The algorithm walks each shared window in 15-minute steps and keeps a slot only if it is free for every member, plus 30 extra minutes after the meeting when the host turns on extra buffer. With target dates, it searches outward from each target (the same day, then one day on either side, and so on) until it has 10 candidates per target. Without them, it collects 10 candidates from the earliest days.

### Step 4: Score each slot

Every candidate gets three scores between 0 and 1, which are combined with fixed weights:

**Proximity:** 1 on a target date, halving with each day away. Without target dates every slot gets 1.

**Position:** the shared window splits into morning, afternoon, and evening thirds. The host's preferred third scores 1, the neighboring third 0.5, and the opposite third 0.25.

**Buffer:** the slot is widened by 5, 10, 15, 30, 45, and 60 minutes in turn until it hits a conflict. Clearing all six scores 1 and clearing five scores 0.25, with each step below that halving again. A slot that clears none is dropped.

```python
score = 0.5 * proximity_score + 0.35 * position_score + 0.15 * buffer_score
```

### Step 5: Return ranked slots

Candidates are sorted by score, with earlier start times breaking ties, and the top 5 go back to the host. When the host books one, `book_meeting` creates the event on the host's and every member's Google Calendar, saves the event IDs so a reschedule or cancellation can remove them, and emails each member an invite through Resend.

## Getting Started

**1. Set up the accounts and tools**

You need Node.js 20.19+, Python 3.11, and the Firebase CLI (`npm install -g firebase-tools`). Chronos also depends on four outside services: a Firebase project on the Blaze plan with Auth, Firestore, Functions, and Hosting enabled; a Google Cloud OAuth client with the Google Calendar API enabled and `http://localhost:5173/auth/google/callback` as a redirect URI; a Resend account with a verified sending domain; and, optionally, a Sentry project for error monitoring.

**2. Clone the repository**

```bash
git clone https://github.com/your-username/Chronos.git
cd Chronos
```

**3. Add your environment variables**

Copy both templates, fill in the Firebase web config, the OAuth client, and your Resend key, and add `VITE_GOOGLE_CLIENT_ID` to `.env.local` (the template leaves it out).

*macOS / Linux:*

```bash
cp .env.example .env.local
cp functions/.env.example functions/.env
```

*Windows:*

```powershell
copy .env.example .env.local
copy functions\.env.example functions\.env
```

**4. Install dependencies**

*macOS / Linux:*

```bash
npm install
cd functions
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cd ..
```

*Windows:*

```powershell
npm install
cd functions
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
cd ..
```

**5. Connect Firebase and deploy the backend**

The web app calls the deployed Cloud Functions even when it runs locally, so deploy the functions and Firestore rules once before the first run.

```bash
firebase login
firebase use --add
firebase deploy --only functions,firestore
```

**6. Run the app**

*Local:*

```bash
npm run dev
```

*Production:*

```bash
npm run build
firebase deploy --only hosting,functions,firestore
```

## License

MIT
````

## How it Works, sections format (Citation Chain)

Citation Chain has three distinct parts rather than one pipeline, so How it Works uses sections. Each section opens with its screenshot, keeps paragraphs to two or three sentences, and turns parallel facts into bullets with bold lead-ins. The section titles carry no numbers.

````markdown
## How it Works

### Research Paper Extraction

<img src="https://github.com/user-attachments/assets/d69f22ad-1427-4a36-92e4-4a72c0c2a238" alt="Landing search screen" width="100%">

You can start from a PDF or from a title or DOI typed into the search bar. For a PDF, the browser reads the title and DOI from the first page with `unpdf`, and the file is saved to Supabase Storage so it can be summarized later.

The paper is then resolved through two scholarly APIs:

- **OpenAlex** is the source of truth. It supplies the research field, publication year, and citation counts that shape the graph.
- **Semantic Scholar** only fills gaps, such as a missing title, author list, or abstract. Its requests are spaced at least 1.1 seconds apart, with backoff when it rate-limits.

Both clients share an in-memory cache that keeps results for an hour and merges identical requests that are already in flight, which keeps a large graph well under both rate limits. Any cited paper still missing a title, authors, DOI, or abstract is left out, so every node in the graph opens to complete metadata.

### Citation Graph Layout

<img src="https://github.com/user-attachments/assets/d9317266-f7a9-4c31-9cc0-8254d3d2764c" alt="Citation graph view" width="100%">

The uploaded paper sits at the center, and every paper it cites branches off it as a node. React Flow draws the graph from a d3-force layout that runs once, up front, with collision forces that keep nodes from overlapping.

Three facts about each paper decide how its node looks:

- **Size** grows with the square root of how many times the paper has been cited, between a fixed minimum and maximum, so one famous paper can't crowd out the rest.
- **Color** comes from the paper's research field. OpenAlex sorts papers into 26 fields across 4 domains, and each domain has its own color family: greens for life sciences, reds for health sciences, blues for physical sciences, and ambers for social sciences.
- **Shade** follows publication year. The newest paper in the graph keeps its full color, and the oldest fades most of the way to white.

Click any node to read its metadata and abstract, or to generate an in-depth summary with Claude. The root paper's summary is free, and each graph allows 3 more.

### AI Assistant

<img src="https://github.com/user-attachments/assets/c662f205-f866-4734-b58d-b2b58d8015c3" alt="AI chat assistant panel" width="100%">

The assistant answers questions about the graph on screen: how two papers relate, which methods a study used, or where the open research gaps are. It runs on Claude Sonnet 4.5 and grounds its answers in two tiers of Supermemory memory for the session:

- **Light summaries** of every paper in the graph, built from OpenAlex metadata when the graph loads.
- **In-depth summaries** of the papers you chose to summarize.

The full list of papers in the graph also travels with every message, so the assistant can say which papers are in the graph, or how many, without searching. When a question needs more than a light summary, it asks you to generate the in-depth summary instead of guessing.

Once a session has been closed for 30 minutes, its memories and uploaded PDF are deleted.

```ts
const { searchMemories, addMemory } = supermemoryTools(
  process.env.SUPERMEMORY_API_KEY!,
  { containerTags: [containerTag(sessionId)] }
)
return new ToolLoopAgent({
  model: anthropic("claude-sonnet-4-5"),
  instructions: buildInstructions(roster),
  tools: { searchMemories, addMemory },
  stopWhen: stepCountIs(8),
})
```
````

## Project images in the intro

The images go after the description and link bullets, with `<br>` on the line before them.

One image stands alone at full width:

```html
<br>

<img src="docs/images/dashboard.png" alt="Dashboard with the five ranked meeting slots" width="100%">
```

Two or more images go in a two-column table with `count / 2` rows. GitHub draws a border around every cell. The count must be even; with three images, ask for a fourth or drop one.

```html
<br>

<table>
  <tr>
    <td><img src="https://github.com/user-attachments/assets/d69f22ad-1427-4a36-92e4-4a72c0c2a238" alt="Landing search screen" width="100%"></td>
    <td><img src="https://github.com/user-attachments/assets/d9317266-f7a9-4c31-9cc0-8254d3d2764c" alt="Citation graph view" width="100%"></td>
  </tr>
  <tr>
    <td><img src="https://github.com/user-attachments/assets/3f1b7ad7-da9c-48ed-b859-c14cd86000c9" alt="Paper node dialog with in-depth summary" width="100%"></td>
    <td><img src="https://github.com/user-attachments/assets/c662f205-f866-4734-b58d-b2b58d8015c3" alt="AI chat assistant panel" width="100%"></td>
  </tr>
</table>
```

## System Overview

A reference diagram for a project with hardware, ML models, an API, and a dashboard. Sources sit at the top, each arrow is labeled with how data moves, the central service lists what each part produces, and the output sits at the bottom.

```
     Aqualert AI               Compost AI              Energy Loss
   (Raspberry Pi 0)        (EfficientNet-B0)        (Synthetic data)
   Ultrasonic Sensor          Arduino Uno           energy_logs.csv
         │                         │                        │
         ▼ POST /api/water/live    ▼ POST /api/waste/live   ▼ loaded at startup
  ┌──────────────────────────────────────────────────────────────────────┐
  │  Pulse Agent AI  (FastAPI)                                           │
  │    Random Forest      ──► Water + Waste + Energy + Events summaries  │
  │    Event Forecasting  ──► Predicted servings and resource needs      │
  │    RAG + Gemma        ──► Voice agent answers in 6 languages         │
  │    Priority Ranking   ──► Top action cards ranked by confidence      │
  └──────────────────────────────────────────────────────────────────────┘
         │
         ▼
  Next.js dashboard (action cards | live data | event forecasting | voice agent)
```

## Repository Layout (Citation Chain)

Rendered by `scan_repo.py --render` from a `layout.txt` that lists every directory plus the one or two files a reader looks for first.

```
citation-chain/
├── app/                       <- Next.js App Router pages and routes
│   ├── api/                   <- Server routes called by the client
│   │   ├── chat/              <- Streams AI assistant chat replies
│   │   │   └── history/       <- Loads saved chat messages per session
│   │   ├── citations/         <- Resolves papers and fetches outbound citations
│   │   ├── papers/            <- Paper ingestion, status, and summaries
│   │   │   ├── ingest-graph/  <- Stores light summaries in Supermemory
│   │   │   ├── status/        <- Polled paper indexing status checks
│   │   │   └── summary/       <- Streams in-depth Claude paper summaries
│   │   └── session/           <- Creates and tracks user sessions
│   │       ├── delete/        <- Hard-deletes a session and its data
│   │       ├── end/           <- Soft-ends sessions when tabs close
│   │       └── pdf/           <- Uploads PDFs to Supabase Storage
│   └── page.tsx               <- Search, upload, and graph screen
├── components/                <- React components for the interface
│   ├── chat/                  <- AI assistant chat widget pieces
│   ├── graph/                 <- Citation graph nodes, legend, field pills
│   └── ui/                    <- shadcn/ui primitives used across pages
├── docs/                      <- Design notes for the AI chat
├── hooks/                     <- Shared React hooks for layout
├── lib/                       <- API clients, graph layout, color logic
│   ├── agents/                <- Claude citation agent and its tools
│   └── supabase/              <- Supabase clients for browser and server
├── public/                    <- Static assets served at the root
└── package.json               <- Dependencies and Bun scripts
```

