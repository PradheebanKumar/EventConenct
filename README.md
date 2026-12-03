# EventConnect — AI Event Discovery & Project Matching

> **A full-stack academic project for collecting technology events, matching them to student projects, saving opportunities, and providing conversational event assistance.**

**React 18 · FastAPI · MongoDB · Sentence Transformers · Gemini · Groq**

---

## 1. Project Title & Executive Overview

**EventConnect** brings hackathons, competitions, workshops, and other academic technology events into a shared MongoDB catalogue. Students can register, maintain project titles and interests, discover semantically related events, bookmark opportunities, and receive in-app notifications. An authenticated assistant searches events, reads account information, compares projects, generates pitch advice, and adds projects through chat.

### The Problem It Solves

- Event information is scattered across platforms with different formats.
- Keyword matching alone misses events related to a project's meaning and technologies.
- Students need one place to track saved opportunities and approaching deadlines.

### Core Value Proposition

The recommendation engine encodes event text and project interests with `all-MiniLM-L6-v2`, then ranks events by cosine similarity. The conversational assistant combines application tools, MongoDB records, recent conversation history, a Groq router, and a Gemini response generator with a Groq fallback. Event registration itself happens on the external organizer's website.

> **Verification scope:** Behavior below is verified by source inspection. Live database connectivity, provider access, scraper availability, installation, and application execution were not verified during this documentation audit. No public deployment configuration or automated test suite is included in this checkout.

---

## 2. Key Features (Verified Implementation)

- **Multi-source collection:** Eight enabled adapters normalize records, categorize organizers, and check duplicate source IDs and titles.
- **Semantic discovery:** Project titles and interests produce up to ten recommendations. Free-text event search ranks by similarity before applying type, mode, and organizer-category filters.
- **Event browsing:** Pagination, regex-based API filters, source breakdowns, most-saved events, and upcoming deadlines.
- **Accounts and projects:** JWT authentication, bcrypt password hashing, profile retrieval/update, and embedded project CRUD. The Profile UI exposes project addition/deletion and notification preferences; update endpoints also exist.
- **Bookmarks:** Saved event IDs are stored on user documents; event save counters drive trending results.
- **Pitch advice:** Gemini generates an event-specific pitch angle, demo suggestion, and project title, with Groq fallback on primary failure.
- **Conversational assistant:** Seven allowlisted tools, persistent backend history, browser-persisted messages, and an SSE response protocol. Some requests return tool results directly without Gemini generation.
- **In-app notifications:** New-match alerts, deadline checks, and a scheduled weekly digest write notification documents. No email, SMS, or push-delivery integration is implemented. Reminder/digest defects are documented in section 17.
- **Scheduled maintenance:** Six-hour scraping, daily deadline checks, and expiration cleanup run inside the API process.

---

## 3. Visual Architecture & Design Assets

This diagram is derived from current source. No standalone application screenshots or architecture-image assets are present in the checkout.

```mermaid
flowchart TD
    Browser["React SPA: src/"] -->|"Axios JSON + Bearer token"| API["FastAPI: Main.py + routes/"]
    Browser -->|"fetch POST /agent/chat; SSE response"| Agent["agent.py"]
    API --> Auth["JWT validation + bcrypt"]
    Auth --> DB[("MongoDB: eventconnect")]
    API --> DB
    API --> Recs["recommender.py: MiniLM + cosine similarity"]
    DB -->|"Up to 5000 active events"| Cache["Process-local event and embedding cache"]
    Cache --> Recs
    Agent -->|"Tool selection"| Groq["Groq: openai/gpt-oss-20b"]
    Agent --> Tools["Seven application tools"]
    Tools --> DB
    Tools --> Recs
    Agent -->|"Response generation"| Gemini["Gemini: gemini-flash-latest"]
    Agent -->|"Timeout/quota fallback"| Groq
    Agent -->|"Session history"| DB
    Recs -->|"Pitch advice"| Gemini
    Recs -->|"Pitch fallback"| Groq
    Agent -.->|"Optional tracing"| Trace["LangSmith"]
    Scheduler["APScheduler in API process"] --> Scrapers["Eight enabled source adapters"]
    Sources["External APIs / HTML / Apify"] --> Scrapers
    Scrapers -->|"Normalize, deduplicate, insert/update"| DB
    Scrapers -->|"Refresh after run"| Cache
    Scheduler --> Notifier["notifier.py: alerts, digest, archive"]
    Scrapers -->|"New-event match alerts"| Notifier
    Notifier --> DB
```

The repository's report and presentation are historical academic artifacts. Their proposals are not authoritative for the current implementation: the extracted report describes Angular/Node.js, while current source uses React/FastAPI.

---

## 4. Technology Stack

Frontend versions are declared ranges from [package.json](package.json). Python dependencies in [requirements.txt](requirements.txt) are **unpinned**; no tested Python dependency-version combination is claimed.

| Layer / Capability | Technology | Declared Version / Identifier | Verified Role |
| :--- | :--- | :--- | :--- |
| UI | `react`, `react-dom` | `^18.2.0` each | Components, hooks, root rendering |
| Routing | `react-router-dom` | `^7.18.7` | Browser routes and login redirects |
| HTTP | `axios` | `^1.6.7` | JSON requests and Bearer-token interceptor |
| Frontend tooling | `vite`, `@vitejs/plugin-react` | `^8.4.1`, `^6.3.1` | Development server, React transform, build |
| Styling | `tailwindcss`, `postcss`, `autoprefixer` | `^3.4.1`, `^8.4.35`, `^10.4.17` | Utility styles and CSS processing alongside custom CSS |
| API/server | `fastapi`, `uvicorn[standard]` | Unpinned | ASGI routes, dependency injection, OpenAPI, SSE |
| Validation | `pydantic[email]` | Unpinned | Typed request bodies and email validation |
| Persistence | `motor`, `pymongo` | Unpinned | Async MongoDB access and BSON `ObjectId` handling |
| Authentication | `python-jose[cryptography]`, `bcrypt` | Unpinned | JWT signing/verification and password hashing |
| Configuration | `python-dotenv` | Unpinned | Backend environment loading |
| Semantic retrieval | `sentence-transformers`, `torch` | `all-MiniLM-L6-v2`; packages unpinned | Embeddings, cosine similarity, top-k selection |
| Pitch generation | `google-genai` | `gemini-flash-latest` | Direct Gemini SDK call in `explain_match()` |
| Agent orchestration | `langchain-core` | Unpinned | Message objects; custom routing/tool loop |
| Router/fallback | `langchain-groq` | `openai/gpt-oss-20b` | Groq tool selection and fallback generation |
| Agent generator | `langchain-google-genai` | `gemini-flash-latest` | Gemini invocation through LangChain |
| Optional tracing | `langsmith` | Unpinned | LangChain tracing configured by `agent.py` |
| Scheduling | `apscheduler` | Unpinned | In-process interval and cron jobs |
| Collection | `requests`, `beautifulsoup4` | Unpinned | Synchronous HTTP and HTML parsing |

`scikit-learn` and `python-multipart` are declared but have no direct use in current application source. There is no implemented TF-IDF pipeline, model training, document-upload flow, or separate vector database. The inactive Kaggle adapter imports `kaggle`, which is **not** declared in `requirements.txt`.

---

## 5. Architecture Overview

### Backend Lifecycle and Request Handling

1. [Main.py](Main.py) loads environment configuration and imports the database, recommender, scheduler, and five route modules. Model clients and the Sentence Transformer initialize during imports.
2. Startup deletes events whose `source` is `Static`, builds the active-event embedding cache, starts APScheduler, and counts active events. Startup requires MongoDB and can modify it.
3. FastAPI validates request bodies/query types. Protected handlers use `HTTPBearer` and `get_current_user()` to decode the JWT and retrieve the user by the email subject.
4. Routes call Motor collections, recommendation functions, or the agent. Event/notification MongoDB IDs become strings in JSON; profile responses omit the password hash and MongoDB ID.
5. Shutdown stops the scheduler and closes the database client.

Request handlers live in `routes/`; reusable logic lives in root Python modules. There is no separate controller/service framework. CORS currently allows all origins, methods, and headers with credentials enabled.

### Frontend Architecture and Communication

[index.html](index.html) loads [src/main.jsx](src/main.jsx), which mounts [src/App.jsx](src/App.jsx). React Router defines pages, `AuthContext` manages the user, and page components hold their own form/result/loading state. No Redux or shared server-state cache is configured.

| Browser Route | Page | Main Backend Interaction |
| :--- | :--- | :--- |
| `/login`, `/register` | `Login.jsx`, `Register.jsx` | Submit credentials; store returned `token` and `user` in `localStorage` |
| `/` | `Dashboard.jsx` | Fetch `/user/dashboard` and `/events/stats` concurrently |
| `/discover` | `Discover.jsx` | Load projects/deadlines; submit `/events/recommend` |
| `/events` | `AllEvents.jsx` | Browse `/events` or use `/events/search` for nonempty search text; fetch trending events |
| `/saved` | `SavedEvents.jsx` | Load `/user/saved-events`; filter active/passed records locally |
| `/profile` | `Profile.jsx` | Read profile, add/delete projects, toggle preferences |
| `/notifications` | `Notifications.jsx` | List, mark read, delete, or clear notifications |
| `/ask-ai` | `AskAI.jsx` | POST message/session ID and parse SSE messages |

All pages except login/register use `ProtectedRoute`. This browser check relies on stored user state; protected backend dependencies enforce authorization. Many event/recommendation endpoints remain public despite login protection in the UI.

- [src/api/axios.js](src/api/axios.js) hardcodes `http://127.0.0.1:8000` and attaches the stored token.
- `AskAI.jsx` uses native `fetch` to the same hardcoded host with a separate Authorization header. No `VITE_*` setting or Vite proxy is implemented.
- `EventCard` handles save/unsave, pitch requests, relevance badges, and external registration links. `Sidebar` polls notification counts every 30 seconds. `Navbar.jsx` is retained but not imported by current pages.
- Chat uses per-email `localStorage` keys and keeps the last 30 messages. Clear chat creates a new session ID but does not delete the old MongoDB session.

---

## 6. Repository Structure & Important Modules

Both backend and frontend are configured from the **repository root**.

```text
EventConnect/
├── Main.py                     # FastAPI app, lifecycle, root/admin routes
├── auth.py                     # bcrypt, JWT, current-user dependency
├── database.py                 # Motor client and four collection handles
├── models.py                   # Pydantic request models
├── recommender.py              # MiniLM cache, search, recommendations, pitch
├── agent.py                    # Router, seven tools, generation, history
├── notifier.py                 # Alerts, deadline checks, digest, expiration
├── scheduler.py                # Four recurring jobs
├── routes/
│   ├── __init__.py
│   ├── auth_routes.py
│   ├── user_routes.py
│   ├── event_routes.py
│   ├── notification_routes.py
│   └── agent_routes.py
├── scrapers/
│   ├── __init__.py
│   ├── base_scraper.py          # Common cleaning and error boundary
│   ├── scraper_manager.py      # Adapters, normalization, deduplication
│   ├── devpost_scraper.py
│   ├── ctftime_scraper.py
│   ├── mlh_scraper.py
│   ├── unstop_scraper.py
│   ├── codeforces_scraper.py
│   ├── devfolio_scraper.py
│   ├── hackerearth_scraper.py
│   ├── knowafest_scraper.py
│   ├── kaggle_scraper.py        # Not enabled
│   └── topcoder_scraper.py      # Not enabled
├── src/
│   ├── main.jsx                # React entry point
│   ├── App.jsx                 # Routes and AuthProvider
│   ├── index.css               # Tailwind and custom styles
│   ├── api/axios.js            # API base URL and token interceptor
│   ├── context/AuthContext.jsx
│   ├── components/             # EventCard, Sidebar, ProtectedRoute, old Navbar
│   └── pages/                  # Nine route page components
├── index.html                  # Vite entry HTML
├── package.json                # Frontend dependencies and three scripts
├── package-lock.json           # Resolved frontend dependency graph
├── requirements.txt            # Unpinned Python dependencies
├── vite.config.js              # React plugin; development port 5173
├── tailwind.config.js          # Scan paths, fonts, colors
├── postcss.config.js           # Tailwind and Autoprefixer
├── .env.example                # Backend configuration template
├── .gitignore                  # Secrets, dependency, build/cache exclusions
├── cleanup.py                  # Deletes dummy/static event records
├── dedup.py                    # Deletes duplicate database records
├── backfill_categories.py      # Updates missing organizer categories
├── frontend/                   # Original static HTML/CSS/JS prototype
├── Main.py.bak                  # Previous JSON-backed API
├── scrape.py                   # Legacy standalone Knowafest scraper
├── events_database.json        # Legacy sample data
└── README.md
```

Other tracked materials are `22IT590 Project report.docx`, `Review PPT.pptx`, their text extracts (`extracted_report.txt`, `extracted_ppt.txt`), and three empty `New Text Document` placeholder files. These are not loaded by the application.

The static prototype uses the old `/recommend` route and `id`/`date`/`link` fields. Current routes use `/events/recommend` and `_id`/`registration_deadline`/`registration_link`. `Main.py.bak`, `scrape.py`, and the JSON dataset are not part of current startup; that dataset does not seed MongoDB.

---

## 7. Application Workflows & AI Pipelines

### Event Ingestion and External Integrations

| Enabled Source | Adapter Strategy in Source | Important Detail |
| :--- | :--- | :--- |
| Devpost | GET `https://devpost.com/api/hackathons` | Up to ten pages of open hackathons; parses submission-period end dates |
| CTFtime | GET `https://ctftime.org/api/v1/events/` | Next 180 days; event start date becomes the deadline field |
| MLH | HTML from `https://mlh.io/seasons/2025/events` | Season and parsed year are hardcoded to 2025 |
| Unstop | Apify synchronous actor/dataset request | Requires `APIFY_TOKEN`; requests up to 50 open items |
| Codeforces | GET `https://codeforces.com/api/contest.list` | Keeps `BEFORE` contests; start date becomes the deadline |
| Devfolio | HTML from `https://devfolio.co/hackathons` | Embedded Next.js data, then HTML card fallback |
| HackerEarth | Hackathon and competitive challenge HTML pages | Both categories are currently labeled `Hackathon` |
| Knowafest | HTML from `https://www.knowafest.com/explore/events` | Extracts card title, type, city, date, link |

These are **configured source targets**, not confirmation that remote endpoints currently work. Kaggle and Topcoder adapters exist but are absent from `run_all_scrapers()`.

The manager runs adapters sequentially, loads up to 100,000 existing source IDs/titles for duplicate checks, and normalizes records. It supplies defaults, cleans tags, processes dates, and assigns organizer categories using keyword rules: `IIT`, `NIT`, `Indian College`, `Foreign`, `Industry`, `Government`, `Open Platform`, or `Other`.

A matching source ID updates deadline/date, activity, category, and scrape-time fields rather than replacing the complete event. A matching normalized title is skipped. New records are inserted, eligible users are checked for match notifications, and the recommendation cache refreshes after the run. Errors are usually logged and processing continues; success from the manual trigger does not establish collection success.

### Semantic Recommendation and Search

1. `refresh_cache()` fetches up to **5,000 active MongoDB events** and encodes `title + description + joined tags` with `SentenceTransformer("all-MiniLM-L6-v2")`.
2. A recommendation query combines `project_title` and interests separated by spaces. The same model encodes it; `sentence_transformers.util.cos_sim` compares it with cached event tensors.
3. `torch.topk` selects at most **10 events**, discarding similarities below **0.05**. Results include a string `_id`, `score = round(cosine_similarity * 100, 1)`, and a label.
4. Semantic search selects up to `top_k * 3` candidates, applies the score floor and substring filters for type/mode/organizer category, and returns up to `top_k` matches. The HTTP route defaults to 20; the helper defaults to 30.
5. React renders event cards; an optional request generates pitch advice for an event/project pair.

| Cosine Similarity | Label |
| :--- | :--- |
| `>= 0.50` | Highly Relevant |
| `>= 0.30` and `< 0.50` | Good Match |
| `>= 0.15` and `< 0.30` | Potential Interest |
| `>= 0.05` and `< 0.15` | Low Match |

The percentage is a scaled similarity score, **not a calibrated probability or measured accuracy**. No training/evaluation pipeline is included. Embeddings remain in process memory and rebuild at startup and after scraping; archive/bookmark updates do not refresh them.

### Conversational Assistant (Agentic Retrieval and Generation)

1. Authenticated `POST /agent/chat` receives a message/session ID and loads history from process memory or MongoDB.
2. Groq `openai/gpt-oss-20b` selects allowlisted tools with a **20-second router timeout**. The prompt asks for zero to three tools, but code does not enforce the count and converts an empty selection into `search_hackathons`.
3. Tools run sequentially. Routing uses the current question; recent history is added later to generation.
4. Recognized single-tool profile, saved-event, deadline, or project-comparison requests can return direct answers. Otherwise Gemini `gemini-flash-latest` receives profile context, tool results, and the last six history messages.
5. The Gemini invocation has a **30-second timeout**. Timeout/quota errors trigger Groq fallback, also bounded to 30 seconds. If fallback fails, raw tool results are returned; other generation failures return error text. These are per-call bounds, not an end-to-end deadline; pitch tools make additional model calls.
6. Human/AI messages are appended, trimmed to ten messages, and persisted. Optional LangSmith tracing is configured when `LANGSMITH` is set.

| Tool | Implemented Responsibility |
| :--- | :--- |
| `search_hackathons` | Extract keywords with Groq, then return up to five semantic matches |
| `check_deadlines` | Up to ten active events with deadlines in the next 30 days |
| `get_saved_events` | Up to twenty of the user's saved events |
| `get_user_projects` | Compare the first three projects using up to five matches each and average scores |
| `get_pitch_advice` | Use the first stored project or extract a title; find one match and call `explain_match()` |
| `get_profile` | Format name, email, college, department, project interests, enabled preferences, and saved count |
| `add_project` | Extract title/interests with Groq, check duplicate title, append a user project |

SSE carries `tools`, `text`, and `done` messages. Despite the streaming transport, the Gemini helper calls `.invoke()` and emits the completed response as a text chunk; it does not stream model tokens. Retrieved context informs generation but does not guarantee every generated statement is factual.

### Notifications and Event Expiration

New-event alerts require similarity `>= 0.30`. Deadline checks target 7, 3, and 1 days ahead for saved events or project matches with similarity `>= 0.25`, subject to preferences. Digests consider the first three projects, up to 1,000 active events, and up to three matches per project, then format at most five distinct matches.

Notifications are deduplicated by `(user_email, event_id, type)`. Scheduled archiving marks known expired active events inactive, records `archived_at`, and deletes records archived more than seven days earlier. Manual archiving immediately deletes eligible expired records. Missing/malformed deadline strings are marked `deadline_unknown`; this does not explicitly reactivate already inactive events. Section 17 explains date/reminder defects.

---

## 8. Database Design & Data Flow

[database.py](database.py) constructs an `AsyncIOMotorClient` from `MONGODB_URL` and explicitly selects **`eventconnect`**. Collections are accessed directly: no ODM, migrations, schema validators, or explicit index-creation code is included.

| Collection | Main Fields | Relationships and Operations |
| :--- | :--- | :--- |
| `users` | `name`, `email`, hashed `password`, `college`, `department`, `projects[]`, `saved_events[]`, `notification_prefs`, `created_at` | Registration inserts; profile/preferences use `$set`; projects use `$push`, positional `$set`, `$pull`; bookmarks hold string event IDs |
| `events` | `title`, `description`, `type`, `tags[]`, `city`, `mode`, `registration_deadline`, `event_date`, `registration_link`, `organizer`, `organizer_category`, `source`, `source_id`, `is_active`, `deadline_passed`, `save_count`, `scraped_at`, `archived_at` | Scrapers insert/update; browsing/recommendations read; saves use `$inc`; expiration updates/deletes |
| `notifications` | `user_email`, string `event_id`, `type`, `message`, `read`, `created_at` | Linked by email/event ID; read/delete operations scoped by authenticated email |
| `agent_sessions` | `session_id`, `user_email`, `history[]` | Upserted by session ID; history contains `{role, content}` objects |

MongoDB supplies `_id`. Events may also contain source-specific fields such as `participants` and the cleanup flag `deadline_unknown`. Dates generally use `YYYY-MM-DD` strings; UTC-derived ISO timestamps lack an explicit timezone suffix. Foreign keys and cascading deletes are not enforced.

REST-created projects contain UUID `id`, `title`, `interests`, and `added_on`; chat-created projects omit `added_on`. Preferences default to true for `new_matches`, `deadline_7days`, `deadline_3days`, `deadline_1day`, and `weekly_digest`.

**Example data flow:** Discover submits a project title → the route calls the recommender → cached vectors rank MongoDB event snapshots → JSON cards reach React → saving a card updates the user's bookmark array and the event counter in separate writes. There is no event-create/edit form; ingestion is scraper-driven.

---

## 9. Environment Variables & Configuration

Start with root [.env.example](.env.example). Template placeholders are not working credentials; provide your own values. `.env` is ignored by Git.

| Variable | Requirement / Default | Actual Use |
| :--- | :--- | :--- |
| `MONGODB_URL` | Required for documented setup | Motor URI; code selects `eventconnect` even if the URI names a different database |
| `GEMINI_API_KEY` | Required for full setup | Recommender/agent Gemini clients are constructed at import time |
| `GROQ` | Required for full setup | Groq router, agent fallback, pitch fallback |
| `JWT_SECRET` | Required; no default | Startup explicitly rejects missing values; template advises at least 32 random characters |
| `JWT_ALGORITHM` | Optional; `HS256` | Signing/decoding algorithm |
| `JWT_EXPIRE_MINUTES` | Optional; `10080` (seven days) | Integer token lifetime |
| `APIFY_TOKEN` | Optional; needed for Unstop | Missing token skips that adapter |
| `LANGSMITH` | Optional | Enables tracing; code internally sets `LANGCHAIN_TRACING_V2`, `LANGCHAIN_ENDPOINT`, `LANGCHAIN_API_KEY`, `LANGCHAIN_PROJECT` |
| `APIFY_ACTOR_ID` | In template, **not read from environment** | Unstop uses class constant `RAOROdoZanwmW27ht`; editing this variable has no effect |
| `KAGGLE_USERNAME`, `KAGGLE_KEY` | Inactive adapter only; absent from template | Read by unregistered `kaggle_scraper.py` |

There is no application environment setting for frontend API address, database name, model names, thresholds, CORS origins, or scheduler timezone. Those choices are in source. Startup without Gemini/Groq credentials is not supported by this documented setup because clients initialize before requests arrive.

---

## 10. Installation & Local Setup

### Prerequisites

- Python with `venv` and pip. Source uses Python 3.10+ syntax; the complete supported runtime/dependency matrix is unverified because Python dependencies are unpinned.
- Node.js/npm compatible with [package-lock.json](package-lock.json). Vite and its React plugin require Node `^20.19.0` or `>=22.12.0`; native/transitive packages may impose stricter constraints. Node 22.13+ satisfies the inspected Node 22 constraints.
- Reachable MongoDB with read/write credentials for `eventconnect`. The template targets Atlas; configure a database user and network access for the backend host. Code forces TLS, so default non-TLS local MongoDB is not a drop-in replacement.
- Gemini/Groq credentials and optional Apify/LangSmith credentials.
- Network access for installation, the first uncached Sentence Transformer load, and enabled providers/sources.

### Step 1: Obtain the Repository

If already in this checkout, remain at its root. Its configured Git origin is `https://github.com/Mohan0404/EventConnect.git`:

```bash
git clone https://github.com/Mohan0404/EventConnect.git
cd EventConnect
```

The original README used this alternative clone target, retained for provenance. Its availability and relationship to the current origin were **not verified**. Choose one clone target, not both.

```bash
git clone https://github.com/PradheebanKumar/EventConenct.git
cd EventConenct
```

### Step 2: Configure and Install the Python Backend

From the root, preserve the original environment name and commands:

```bash
python -m venv venv
```

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
source venv/bin/activate
```

Install dependencies in the activated environment:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Step 3: Configure Environment and Database

For a new setup, copy the template using your shell's command. Preserve an existing configured `.env` instead of overwriting it.

```powershell
Copy-Item .env.example .env
```

```bash
cp .env.example .env
```

Provide the values in section 9. MongoDB creates collections on first writes; there is no migration or current seed-import command. Empty databases return empty recommendations until collection. The legacy JSON file is not imported automatically.

### Step 4: Install the Frontend

In a second terminal at the **same root**, not inside legacy `frontend/`:

```bash
npm install
```

No separate frontend `.env` is consumed by current code. Installation commands are documented but were not executed during the README audit.

---

## 11. Running the Application

### Terminal 1: FastAPI Backend

Activate the Python environment as above, then use the case-correct ASGI module:

```bash
python -m uvicorn Main:app --host 0.0.0.0 --port 8000
```

This command follows the existing `Main.py` app object and declared Uvicorn dependency, bypassing the direct script's lowercase import string.

**Original command and correction:** The previous README used `python main.py`. It is retained below for comparison, but is not the recommended command for this checkout:

```powershell
python main.py
```

The tracked file is `Main.py`, and its direct-execution block calls `uvicorn.run("main:app", ...)`. Changing only the command to `python Main.py` still leaves that internal mismatch. A read-only module-discovery check in this Windows checkout found `Main` but not `main`; a case-insensitive filesystem alone does not make the internal import reliable. Use `Main:app` above. No source rename or code fix is included in this documentation change.

### Terminal 2: React Frontend

From the repository root:

```bash
npm run dev
```

`vite.config.js` sets port 5173. Use Vite's printed address if that port is occupied. FastAPI does not serve the React application or production assets.

| Interface | Local URL | Purpose |
| :--- | :--- | :--- |
| React UI | [http://127.0.0.1:5173](http://127.0.0.1:5173) | Registration, discovery, saved events, profile, assistant |
| API root | [http://127.0.0.1:8000](http://127.0.0.1:8000) | Message and active-event count; depends on MongoDB |
| Swagger UI | [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) | Request schemas and interactive operations |
| ReDoc | [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc) | Alternative generated reference |
| OpenAPI | [http://127.0.0.1:8000/openapi.json](http://127.0.0.1:8000/openapi.json) | Generated API schema |

### Collection and Maintenance Commands

The six-hour interval does not request an immediate startup scrape. To populate events without waiting, the original manual trigger is:

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8000/admin/scrape
```

It confirms only that a background task was created. Check backend logs/event listings for results. It writes MongoDB data and can invoke Apify and match notifications.

The original expiration-cleanup command is preserved below. **It deletes eligible expired event records**, rather than just hiding them:

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8000/admin/archive
```

| Scheduled Job | Schedule in Code | Effect |
| :--- | :--- | :--- |
| Event collection | Every 6 hours | Scrape and refresh recommendation cache |
| Deadline notifications | Daily at 9:00 AM | Check deadlines and write alerts |
| Archive and cleanup | Daily at midnight | Deactivate expired events; delete sufficiently old archived records |
| Weekly digest | Monday at 9:00 AM | Matching-event notification, subject to deduplication defect |

The scheduler has **no explicit timezone**; cron uses the environment's default timezone. Date calculations use UTC. Jobs run only while the API runs. Each worker would create its own scheduler, so the documented command uses one worker.

`cleanup.py`, `dedup.py`, and `backfill_categories.py` are database-mutating utilities, not setup/tests. The first two delete data; all three execute work when imported. Review source and the target database before deliberate maintenance use.

### Production Build and Local Preview

Both scripts exist in `package.json`:

```bash
npm run build
npm run preview
```

Build produces Vite's `dist/` output; preview serves it locally. The API is still required, and the client retains its hardcoded loopback address. No production hosting/container/reverse-proxy configuration is supplied.

---

## 12. Troubleshooting Common Setup Issues

| Symptom | Source-Backed Cause / Check | Action |
| :--- | :--- | :--- |
| Cannot import `main` | File is `Main.py`; direct execution imports `main:app`; this also failed module discovery on the inspected Windows environment | Use the case-correct Uvicorn command in section 11 |
| `JWT_SECRET is not set` | `auth.py` rejects empty secret | Configure root `.env` before startup |
| Startup fails on database access | Startup queries/deletes through Motor; TLS is forced | Check URI, credentials, network access, and TLS support |
| Slow initial model load | Sentence Transformer loads during import | Allow uncached model download; availability is environment-dependent |
| UI cannot reach backend | Axios and Ask AI target `127.0.0.1:8000` | Run API there; remote deployment requires changes to both source locations |
| Empty events/recommendations | Empty database, filters, or failed collection | Check API count and logs; trigger collection when intended |
| Unstop skipped | Missing `APIFY_TOKEN` | Supply token; `APIFY_ACTOR_ID` alone has no effect |
| AI fallback/error | Provider timeout, quota, or other failure | Check credentials and backend logs; live provider availability is unverified |
| Expired events in semantic results | Archive does not refresh cache | Later scraping refreshes it; restart also rebuilds it and performs startup cleanup |
| Missing one-day alerts/repeated digests | Section 17 defects | Source changes are required; normal preference changes do not resolve them |
| Unsupported Node version | Locked tools have engine constraints | Use a runtime satisfying section 10's lockfile constraints |

---

## 13. REST API Reference

Routes mount directly at the API root: **no `/api/v1` prefix**. `JWT` means `Authorization: Bearer <token>` is required. Path IDs are strings; event/notification handlers generally convert them to MongoDB `ObjectId` values.

### Public, Event, and Maintenance Routes

| Method | Endpoint | Auth | Input | Success Response / Effect |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/` | Public | None | `message`, `total_active_events`, `docs` |
| `POST` | `/auth/register` | Public | JSON `name`, `email`, `password`, `college`, `department` | `message`, `token`, public `user` fields |
| `POST` | `/auth/login` | Public | JSON `email`, `password` | `message`, `token`, public `user` fields |
| `GET` | `/events` | Public | Optional `type`, `mode`, `tag`, `search`, `source`, `org_category`; `skip=0`, `limit=20` | `events`, `total`, `skip`, `limit`, `has_more`; active records by scrape time |
| `GET` | `/events/stats` | Public | None | `total_events`, `hackathons`, `competitions`, `workshops`, `online_events`, `total_users`, `sources[]`, `org_categories[]` |
| `GET` | `/events/trending` | Public | Query `limit=10` | `trending[]`, descending save count |
| `GET` | `/events/deadline-soon` | Public | Query `days=7` | `events[]`, `total`; at most 50 active/non-passed records in range |
| `POST` | `/events/recommend` | Public | JSON `project_title`, optional `interests=[]` | `project_title`, `recommendations[]`, `total` |
| `GET` | `/events/search` | Public | Required `q`; `limit=20`; optional `type`, `mode`, `org_category` | `results[]`, `total`, `query`; total counts returned matches |
| `GET` | `/events/{event_id}` | Public | Event ID | Event document, including inactive records |
| `POST` | `/events/{event_id}/explain` | Public | Event ID; JSON `project_title` | `explanation` string |
| `POST` | `/events/{event_id}/save` | JWT | Event ID | `message`; append bookmark/increment counter |
| `DELETE` | `/events/{event_id}/save` | JWT | Event ID | `message`; remove bookmark/decrement counter |
| `POST` | `/admin/scrape` | Public | None | `message`; starts background scrape, or returns `error` |
| `POST` | `/admin/archive` | Public | None | `message`; immediate cleanup, or returns `error` |

`GET /events?search=...` uses MongoDB regex matching across fields; `GET /events/search?q=...` uses embedding similarity. They are separate search paths.

### User, Notification, and Agent Routes

All routes in this table require JWT.

| Method | Endpoint | Input | Success Response / Effect |
| :--- | :--- | :--- | :--- |
| `GET` | `/user/profile` | None | User document without `_id`/`password` |
| `PUT` | `/user/profile` | Optional JSON `name`, `college`, `department` | `message`; updates non-null fields |
| `GET` | `/user/dashboard` | None | `saved_count`, `projects_count`, `unread_notifications`, `upcoming_deadlines[]`, `top_recommendations[]`, `name`, `email` |
| `POST` | `/user/projects` | JSON `title`, optional `interests=[]` | `message`, new `project` |
| `PUT` | `/user/projects/{project_id}` | UUID; JSON `title`, optional `interests=[]` | `message`; updates embedded project |
| `DELETE` | `/user/projects/{project_id}` | Project UUID | `message`; removes project |
| `POST` | `/user/save-event/{event_id}` | Event ID | `message`; same save behavior as event-route alias; used by React |
| `DELETE` | `/user/save-event/{event_id}` | Event ID | `message`; removes bookmark/decrements counter; used by React |
| `GET` | `/user/saved-events` | None | `saved_events[]`, `total`; at most 200 records with derived `deadline_status` |
| `PUT` | `/user/notification-prefs` | Optional booleans `new_matches`, `deadline_7days`, `deadline_3days`, `deadline_1day`, `weekly_digest` | `message`; updates non-null preferences |
| `GET` | `/notifications` | None | Latest 50 `notifications[]`; `unread_count` across all unread records for the current user |
| `PUT` | `/notifications/read-all` | None | `message`; marks user's unread notifications read |
| `PUT` | `/notifications/{notif_id}/read` | Notification ID | `message`; updates user-owned record |
| `DELETE` | `/notifications` | None | `message` containing deleted count |
| `DELETE` | `/notifications/{notif_id}` | Notification ID | `message`; deletes user-owned record |
| `POST` | `/agent/chat` | JSON `message`, `session_id` | `text/event-stream` with `tools`, `text`, `done` payloads |

### Payload Examples

Request to `POST /events/recommend`:

```json
{
  "project_title": "Smart irrigation using IoT",
  "interests": ["IoT", "AI/ML"]
}
```

Illustrative response when no events qualify:

```json
{
  "project_title": "Smart irrigation using IoT",
  "recommendations": [],
  "total": 0
}
```

Request to `POST /agent/chat` with a valid Bearer token:

```json
{
  "message": "Show my saved events",
  "session_id": "example-session-id"
}
```

Illustrative SSE framing; actual routing/text depend on the request and user data:

```text
data: {"type": "tools", "tools": ["get_saved_events"]}

data: {"type": "text", "text": "You have no saved events yet."}

data: {"type": "done"}

```

### Validation and Error Behavior

- Success handlers default to **200**, including registration/mutations. No explicit response models are declared: generated docs expose request models but do not fully specify response dictionaries.
- FastAPI/Pydantic validates required fields/types and email format (**422**). Backend constraints do not enforce password length, nonempty project titles, interest-count limits, or positive pagination bounds.
- Duplicate registration/saves return **400**. Invalid login credentials/decoded tokens return **401**. Missing/invalid Bearer-header responses depend on the installed, unpinned FastAPI security implementation.
- Event detail returns **404** for missing/malformed IDs. Explanation returns **404** for missing events and **500** for malformed IDs/other uncaught failures. Provider failures can appear as explanation text inside **200**.
- Save handlers do not consistently validate IDs/event existence before updating bookmarks; malformed IDs can leave partial writes. Project/notification mutations can report success even if no document matched.
- No global error normalizer exists. Some failures are logged/swallowed, some become strings, and others propagate. Admin `error` dictionaries may have status **200**; SSE errors may arrive as `text` after streaming starts.

---

## 14. Testing & Quality Assurance

No automated test files, test-runner configuration, or CI workflow is present. The original README had no test instructions. `package.json` defines only `dev`, `build`, `preview`; **`npm test` is not configured**. No test counts, coverage, performance metrics, or build-pass claim are available.

### Documentation Verification

Documentation was checked against routes/request models, frontend calls, configuration reads, dependency manifests, tracked paths, and original commands. The audit did not install dependencies, launch the API, connect to MongoDB, trigger scrapers, call providers, or execute maintenance. API startup would delete legacy `Static` records and enable scheduled mutations.

### Build Check and Manual Smoke-Test Procedure

After setup, the existing build script is:

```bash
npm run build
```

For deliberate checks against a development database:

1. Start both services; inspect the API root and Swagger UI.
2. Register a development account, sign out, and log in again.
3. Add a project; run Discover and browse/search/filter after collection.
4. Save/unsave a valid event; confirm Saved Events and dashboard counts.
5. Request pitch advice; ask the assistant for saved events; verify chat survives navigation.
6. Inspect preferences and notification read/delete operations. Scheduled delivery needs suitable dates/data and a running scheduler, and remains subject to known defects.

These are **suggested checks, not test results**. They write application data and were not performed during the documentation audit.

---

## 15. Architectural Decisions & Engineering Trade-Offs

These are implications of the implementation, not undocumented author intent.

| Implementation Choice | Benefit | Trade-Off |
| :--- | :--- | :--- |
| MongoDB with embedded projects/bookmarks | Simple account/project reads | No foreign keys, explicit unique indexes, or transactional bookmark/counter updates |
| Local embeddings and in-memory tensors | No remote embedding/LLM call for each recommendation | Startup/memory cost, 5,000-event cap, per-process/stale cache |
| Ranking before filtering | One embedding pool for all filters | Candidate subset can exclude relevant filtered events |
| Groq router plus Gemini generator | Separate tool selection/generation, direct answers, fallback | Provider latency/quotas, parsing errors, no enforced three-tool maximum |
| APScheduler inside FastAPI | No separate worker needed locally | Jobs stop with API, duplicate across workers; blocking scraping/encoding can delay async work |
| SSE around completed responses | Tools and final text arrive separately | No model token streaming; frontend framing limitations |
| Browser `localStorage` | Login/chat restoration across navigation | Tokens/chat accessible to page JavaScript; clear chat does not delete backend history |

---

## 16. Security Considerations

### Implemented Controls

- Passwords are bcrypt-hashed before insertion.
- JWTs carry email subject/expiration; protected routes resolve the current user from MongoDB.
- Profile responses remove password hashes; notification operations include authenticated email.
- Agent tool names use an allowlist; `.env` is ignored by Git.

### Verified Gaps

- **Admin access:** Scrape/archive endpoints have no authentication or role check; archive deletes records. Expensive recommendation/explanation endpoints are also public, with no rate limiter.
- **Database TLS:** Motor uses `tlsAllowInvalidCertificates=True`. TLS is enabled, but certificate validation/server identity verification is disabled.
- **Session ownership:** History is loaded/upserted by `session_id` alone, without authenticated email filtering; another session ID can cross account boundaries.
- **Model-output rendering:** `AskAI.jsx` converts output into HTML and uses `dangerouslySetInnerHTML` without sanitization; tokens are in `localStorage`.
- **Input/persistence controls:** Browsing input becomes regex expressions; size/rate bounds and robust mutation validation are absent. Email registration checks are not backed by a unique index declared in repository code.
- **External data sharing:** AI calls can include profile/project data, chat, and event tool results. Optional tracing sends data to LangSmith. Logs/error strings are not consistently redacted.

These are observations, not fixes included in this README change. Address them before exposure beyond a controlled development environment.

---

## 17. Known Limitations & Potential Enhancements

Next steps are suggestions, not implemented features or a committed roadmap.

| Area | Current State (Verified) | Potential Next Step |
| :--- | :--- | :--- |
| Startup portability | `Main.py` directly imports lowercase `main:app` | Align casing; meanwhile use documented ASGI command |
| Reproducibility | Unpinned Python dependencies, no tested environment matrix | Pin compatible versions and verify installation |
| One-day reminders | Stored `deadline_1day`, but checker queries `deadline_1days` | Align preference key |
| Digest recurrence | All digests use empty event ID/type `weekly_digest`; no period in dedup key | Add a week key so an existing digest does not suppress later ones |
| Deadline quality | Several sources use event start/end dates; normalization compares midnight with current UTC and can expire today's events | Preserve date semantics and use consistent cutoffs |
| Unknown deadlines | Cleanup uses a date-shape regex, not calendar validation; saved-event rendering assumes parseable nonempty dates | Validate dates consistently throughout |
| MLH freshness | Fixed 2025 season and year | Configure current season/date parsing |
| Cache consistency | Archive/save operations leave cached event snapshots unchanged | Invalidate/update after relevant writes |
| Scraper deduplication | Some source IDs use process-dependent Python `hash(title)`; equal titles can conflate events | Stable IDs and database indexes |
| Bookmark integrity | Separate writes; repeated unsaves decrement counters; deleted events leave dangling IDs | Idempotent mutations and reference cleanup |
| Semantic pagination | UI requests its current result window; returned total is that window's count and can hide Load more | Consistent pagination/has-more contract |
| Chat transport/history | No partial-line SSE buffering; history lacks ownership filter/deletion endpoint | Robust framing and scoped history management |
| Dashboard pitch | UI reads title from a `projects` field absent in dashboard response | Return/load project title for the card |
| UI resilience | Several errors are swallowed; Profile can stay loading after failed read; mobile sidebar hides without replacement navigation | Visible errors and complete responsive navigation |
| Background work | Synchronous HTTP runs inside async manager; no durable queue | Isolate blocking work and expose job status |
| Deployment/evaluation | No hosting setup, automated tests, relevance evaluation, or verified live provider/source results | Establish checks before availability/accuracy claims |

---

## 18. Contributing

Focus changes on the current React/FastAPI application. Keep route contracts, callers, and authentication documentation consistent. Treat the prototype and academic proposals as historical context.

For frontend changes, use the configured build and report the outcome. For backend changes, describe the development database and manual checks until tests exist. Exclude credentials and `.env` contents. Explain data deletion, migrations, provider requirements, and cache/scheduler effects in change descriptions.

---

## 19. License & Acknowledgments

### License

This is an academic project. No formal license file is present, so this README does not claim an open-source redistribution license. Consult maintainers about licensing before redistribution.

### Acknowledgments

The implementation uses React, Vite, Tailwind CSS, FastAPI, Uvicorn, MongoDB/Motor, Sentence Transformers/PyTorch, LangChain, Google Gemini, Groq, optional LangSmith tracing, APScheduler, Requests, BeautifulSoup, and Apify. Event sources are listed in section 7; provider support/data availability were not independently verified.

---

## 20. Quick-Start Checklist

- [ ] Work from the root containing `Main.py` and `package.json`.
- [ ] Create `venv` with `python -m venv venv` and activate it for your shell.
- [ ] Run `python -m pip install --upgrade pip` and `pip install -r requirements.txt`.
- [ ] Copy `.env.example` only for a new setup; configure MongoDB, Gemini, Groq, JWT.
- [ ] Confirm the target database is appropriate for startup cleanup and scheduled writes.
- [ ] Start `python -m uvicorn Main:app --host 0.0.0.0 --port 8000`.
- [ ] In a second root terminal, run `npm install` and `npm run dev`.
- [ ] Open the UI on port 5173 and register/login.
- [ ] If empty, deliberately trigger collection as described in section 11.
- [ ] Add a project, discover events, save an event, and try Ask AI.
- [ ] Run `npm run build` to check the frontend; no automated test command is defined.
