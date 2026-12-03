# EventConnect

EventConnect is a full-stack platform for discovering, recommending, saving, and tracking hackathons and academic technology events. It combines multi-source event collection, Sentence-BERT semantic retrieval, deadline notifications, and an Agentic RAG assistant that safely uses application tools against live MongoDB data.

## What the application does

- Aggregates events from multiple public platforms into one normalized repository.
- Matches a student's project and interests to events by semantic meaning, not only keywords.
- Supports event type, mode, and organizer-category filters.
- Saves events and tracks active, passed, and unknown-deadline records.
- Generates project-aware pitch guidance.
- Creates reminders for new matches and approaching deadlines.
- Provides an authenticated conversational assistant with profile, project, event, saved-event, and deadline tools.

## Current architecture

```text
React + Vite + Tailwind
          |
       FastAPI
          |
  +-------+------------------+
  |                          |
Sentence-BERT           Agentic RAG
semantic retrieval      Groq router
  |                      7 application tools
  |                      Gemini grounded response
  |                      Groq fallback
  +-----------+--------------+
              |
         MongoDB Atlas
   events · users · sessions
              |
     APScheduler + scrapers
```

### Agent request flow

1. The authenticated user sends a message and session ID to `POST /agent/chat`.
2. Groq classifies the request and selects zero to three approved tools.
3. The backend executes those tools against live event and user data.
4. Gemini creates a response grounded in the returned tool results and recent conversation.
5. If Gemini times out or reaches quota, Groq provides the fallback response.
6. The conversation is stored in MongoDB so follow-up questions retain context.

The router and generator are bounded by 20-second and 30-second timeouts respectively.

## Agent tools

| Tool | Responsibility |
|---|---|
| `search_hackathons` | Semantic event search using Sentence-BERT |
| `check_deadlines` | Find events with approaching registration deadlines |
| `get_saved_events` | Read the authenticated user's bookmarks |
| `get_user_projects` | Compare stored projects with matching events |
| `get_pitch_advice` | Generate project- and event-specific pitch guidance |
| `get_profile` | Read profile, interests, projects, preferences, and saved-event information |
| `add_project` | Add a project to the authenticated user's profile through chat |

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite, Tailwind CSS, Axios |
| Backend | FastAPI, Python, Uvicorn |
| Database | MongoDB Atlas with Motor/PyMongo |
| Semantic retrieval | `all-MiniLM-L6-v2`, PyTorch, cosine similarity |
| Agent routing and fallback | Groq `openai/gpt-oss-20b` |
| Grounded response generation | Google Gemini Flash |
| Agent orchestration | LangChain |
| Agent tracing | LangSmith (optional) |
| Scheduling | APScheduler |
| Collection | BeautifulSoup, Requests, and Apify for supported sources |
| Authentication | JWT and bcrypt |

## Enabled event sources

The current scraper manager enables:

- Devpost
- CTFtime
- Major League Hacking (MLH)
- Unstop
- Codeforces
- Devfolio
- HackerEarth
- Knowafest

Every record is normalized before insertion. Duplicate source IDs and titles are checked, and events without valid deadlines remain available with an unknown deadline instead of being treated as expired.

## Repository layout

```text
EventConenct/
├── main.py                 # FastAPI application and lifecycle
├── agent.py                # Router, tools, memory, Gemini executor, fallback
├── recommender.py          # Sentence-BERT cache, search, and recommendations
├── notifier.py             # Match alerts, deadlines, cleanup, weekly digest
├── scheduler.py            # Scheduled scraping and notification jobs
├── routes/                 # Auth, user, event, notification, and agent APIs
├── scrapers/               # Source-specific adapters and scraper manager
├── src/                    # React application
├── package.json            # Frontend dependencies and commands
├── requirements.txt        # Backend dependencies
└── .env.example            # Environment-variable template
```

The React frontend and FastAPI backend are both on the `main` branch. The older `frontend/` directory contains the original static prototype; the current interface is under `src/`.

## Local setup

### 1. Clone the repository

```bash
git clone https://github.com/PradheebanKumar/EventConenct.git
cd EventConenct
```

### 2. Configure the Python backend

```bash
python -m venv venv
```

Activate the environment:

```powershell
# Windows PowerShell
.\venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source venv/bin/activate
```

Install dependencies:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Configure environment variables

Copy the supplied template:

```powershell
Copy-Item .env.example .env
```

```bash
cp .env.example .env
```

Then set the following values in `.env`:

| Variable | Required | Purpose |
|---|---:|---|
| `MONGODB_URL` | Yes | MongoDB Atlas connection string |
| `GEMINI_API_KEY` | Yes | Gemini grounded responses and pitch generation |
| `GROQ` | Yes | Agent routing and fallback model |
| `LANGSMITH` | No | Agent workflow tracing |
| `JWT_SECRET` | Yes | JWT signing secret; use at least 32 random characters |
| `JWT_ALGORITHM` | Yes | Defaults to `HS256` |
| `JWT_EXPIRE_MINUTES` | Yes | Token lifetime |
| `APIFY_TOKEN` | For Apify sources | Apify API token |
| `APIFY_ACTOR_ID` | For Apify sources | Actor used by the configured scraper |

Never commit `.env`; it is intentionally ignored by Git.

### 4. Start the backend

```bash
python main.py
```

- API: `http://127.0.0.1:8000`
- Swagger UI: `http://127.0.0.1:8000/docs`

### 5. Start the frontend

In a second terminal from the repository root:

```bash
npm install
npm run dev
```

The frontend runs at `http://127.0.0.1:5173` and currently calls the API at `http://127.0.0.1:8000`.

## Maintenance commands

With the backend running, trigger all enabled scrapers manually:

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8000/admin/scrape
```

Immediately remove events whose known deadline has passed:

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8000/admin/archive
```

Scheduled jobs run automatically:

| Job | Schedule |
|---|---|
| Event collection | Every 6 hours |
| Deadline notifications | Daily at 9:00 AM |
| Archive and cleanup | Daily at midnight |
| Weekly digest | Monday at 9:00 AM |

## Main API routes

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/auth/register` | Register a user |
| `POST` | `/auth/login` | Authenticate and receive a JWT |
| `GET` | `/events` | List and filter active events |
| `GET` | `/events/search` | Semantic event search |
| `POST` | `/events/recommend` | Project-based recommendations |
| `POST` | `/events/{event_id}/explain` | Project-aware pitch advice |
| `GET` | `/user/dashboard` | Personalized dashboard data |
| `GET` | `/user/profile` | Current profile and projects |
| `POST` | `/user/projects` | Add a project |
| `GET` | `/user/saved-events` | Current user's bookmarked events |
| `GET` | `/notifications` | Notifications and unread count |
| `POST` | `/agent/chat` | Authenticated Agentic RAG chat stream |
| `POST` | `/admin/scrape` | Start a background scrape run |
| `POST` | `/admin/archive` | Immediately clean up expired events |

See `/docs` for the complete request and response schemas.

## Reliability notes

- Semantic search operates over an in-memory embedding cache of up to 5,000 active events.
- Hard filters are applied after semantic ranking.
- Known expired events are archived; records with missing deadlines remain active.
- The agent only selects from the seven approved application tools.
- Gemini quota and timeout failures use the Groq fallback path.
- MongoDB session history enables contextual follow-up questions after a backend restart.

## License

This repository is an academic project. Add a formal license before redistributing or using it in production.
