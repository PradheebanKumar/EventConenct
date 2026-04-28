# EventConnect — AI-Powered Hackathon Recommender

EventConnect scrapes real hackathons and competitions from Devpost, CTFtime, MLH, Codeforces, Devfolio, Unstop, HackerEarth, and Knowafest — then uses BERT to match them to your project.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | FastAPI + Python |
| Database | MongoDB Atlas (Motor async driver) |
| AI Matching | BERT (all-MiniLM-L6-v2) cosine similarity |
| AI Insights | Google Gemini 2.0 Flash |
| Scraping | BeautifulSoup + Apify (for Unstop) |
| Scheduler | APScheduler (scrape every 6h) |
| Auth | JWT + bcrypt |
| Frontend | React + Vite + Tailwind CSS |

---

## Project Structure

```
main branch  →  eventconnect-backend/   (FastAPI)
frontend branch  →  eventconnect-frontend/  (React)
```

---

## Backend Setup

### 1. Clone
```bash
git clone -b main https://github.com/PradheebanKumar/EventConenct eventconnect-backend
cd eventconnect-backend
```

### 2. Create virtual environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables
```bash
cp .env.example .env
```
Open `.env` and fill in your values:

```env
MONGODB_URL=mongodb+srv://<user>:<pass>@cluster0.xxxxx.mongodb.net/eventconnect
GEMINI_API_KEY=AIzaSy...          # from aistudio.google.com
JWT_SECRET=any_random_long_string
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=10080
APIFY_TOKEN=apify_api_...         # from console.apify.com
APIFY_ACTOR_ID=RAOROdoZanwmW27ht
```

### 5. Run
```bash
python main.py
```
Backend runs at → **http://localhost:8000**
API docs at → **http://localhost:8000/docs**

---

## Frontend Setup

### 1. Clone
```bash
git clone -b frontend https://github.com/PradheebanKumar/EventConenct eventconnect-frontend
cd eventconnect-frontend
```

### 2. Install dependencies
```bash
npm install
```

### 3. Run
```bash
npm run dev
```
Frontend runs at → **http://localhost:5173**

---

## Features

- **BERT Semantic Search** — search "AI" and find Smart Agriculture, NLP, Computer Vision events
- **Organizer Filters** — filter by IIT, NIT, Foreign University, Industry, Government
- **AI Pitch Insights** — Gemini explains how to pitch your project to each event
- **Auto Scraping** — fresh events every 6 hours via scheduler
- **Deadline Tracking** — events marked expired automatically, deleted after 7 days
- **Save Events** — bookmark events, track saved count
- **Weekly Digest** — email-style notification every Monday
- **Dashboard** — stats, upcoming deadlines, AI picks

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/register` | Create account |
| POST | `/login` | Get JWT token |
| GET | `/events` | List events (filters: type, mode, org_category) |
| GET | `/events/search?q=` | BERT semantic search |
| GET | `/events/trending` | Most saved events |
| GET | `/events/stats` | Platform statistics |
| POST | `/events/recommend` | BERT recommendations for your project |
| POST | `/events/{id}/explain` | Gemini AI pitch advice |
| POST | `/events/{id}/save` | Save an event |
| GET | `/user/dashboard` | Personal dashboard data |
| POST | `/admin/scrape` | Trigger manual scrape |
