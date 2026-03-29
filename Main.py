from fastapi import FastAPI
from pydantic import BaseModel
from typing import List
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_URL = "https://www.knowafest.com/"
SCRAPE_URL = "https://www.knowafest.com/explore/events"


def scrape_knowafest_featured() -> List[dict]:
    headers = {"User-Agent": "Mozilla/5.0"}

    try:
        resp = requests.get(SCRAPE_URL, headers=headers, timeout=10)
        resp.raise_for_status()
    except Exception as e:
        print("Error scraping Knowafest:", e)
        return []

    soup = BeautifulSoup(resp.text, "html.parser")
    events = []

    for i, card in enumerate(soup.select("a.card.card-ghost.card-transition-zoom.h-100"), start=1):

        type_el = card.select_one("span.badge")
        event_type = type_el.get_text(strip=True) if type_el else "Unknown"

        title_el = card.select_one("p.card-text")
        title = title_el.get_text(strip=True) if title_el else "No Title"

        first_p = card.select_one("div.card-body > p")
        city = ""
        date = ""
        if first_p:
            city = first_p.contents[0].strip().replace('"', "")
            span_date = first_p.select_one("span.fs-6.fw-bold.text-primary")
            if span_date:
                date = span_date.get_text(strip=True)

        href = card.get("href", "")
        link = urljoin(BASE_URL, href)

        events.append({
            "id": i,
            "title": title,
            "description": f"{event_type} in {city}",
            "type": event_type,
            "city": city,
            "date": date,
            "link": link,
        })

    print(f"Scraped {len(events)} events from Knowafest")
    return events


SCRAPED_EVENTS = scrape_knowafest_featured()
EVENTS = SCRAPED_EVENTS if SCRAPED_EVENTS else [
    {
        "id": 1,
        "title": "AI Hackathon on Smart Agriculture",
        "description": "Hackathon for AI and agriculture related projects.",
        "type": "Hackathon",
        "date": "2025-02-10",
        "link": "https://example.com/ai-agri-hack"
    }
]



event_texts: List[str] = [
    f"{e['title']} {e.get('description', '')}" for e in EVENTS
]

vectorizer = TfidfVectorizer()
event_tfidf_matrix = vectorizer.fit_transform(event_texts)


class RecommendRequest(BaseModel):
    project_title: str


@app.get("/")
def root():
    return {"message": "EventConnect backend running"}


@app.get("/events")
def get_events():
    return {"events": EVENTS}

@app.post("/recommend")
def recommend(req: RecommendRequest):
    user_vec = vectorizer.transform([req.project_title])
    sims = cosine_similarity(user_vec, event_tfidf_matrix).flatten()
    top_indices = sims.argsort()[::-1][:5]
    recs = []
    for idx in top_indices:
        if sims[idx] <= 0:
            continue  # skip unrelated events
        ev = EVENTS[idx]
        recs.append({
            "id": ev["id"],
            "title": ev["title"],
            "type": ev["type"],
            "city": ev["city"],
            "date": ev["date"],
            "link": ev["link"],
            "score": float(sims[idx])
        })


    return {"project_title": req.project_title, "recommendations": recs}
