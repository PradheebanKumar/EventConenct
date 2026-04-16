import json
import os
from typing import List, Optional

from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from sentence_transformers import SentenceTransformer, util
import torch

from scrape import scrape_knowafest_featured  # Assumes scrape.py exists and works

app = FastAPI(title="EventConnect API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 1. Initialize Sentence-BERT Model (Downloads automatically on first run)
print("Loading UI Sentence-BERT Model...")
model = SentenceTransformer('all-MiniLM-L6-v2')
print("Model loaded successfully.")

# 2. Data Strategy: Load Hybrid Data
EVENTS = []  

def load_events():
    global EVENTS
    EVENTS.clear()
    
    # 2a. Load Static Database (Our 100% Reliable Source)
    try:
        with open("events_database.json", "r", encoding="utf-8") as f:
            static_events = json.load(f)
            EVENTS.extend(static_events)
            print(f"Loaded {len(static_events)} static events.")
    except Exception as e:
        print(f"Error loading static DB: {e}")
    # 2b. Load Live Scraped Data (Our Live Proof of Concept)
    try:
        scraped_events = scrape_knowafest_featured()
        if scraped_events:
            # Shift IDs so they don't clash with static DB
            max_id = max([e.get('id', 0) for e in EVENTS]) if EVENTS else 0
            for i, ev in enumerate(scraped_events):
                ev['id'] = max_id + i + 1
            EVENTS.extend(scraped_events)
            print(f"Loaded {len(scraped_events)} live scraped events.")
    except Exception as e:
        print(f"Error scraping Knowafest: {e}")

# Call immediately on startup
load_events()

# 3. Pre-compute Embeddings for all Events
# We combine Title, Description, and Tags to get a rich semantic representation
def get_event_text(e: dict) -> str:
    tags = " ".join(e.get("tags", []))
    desc = e.get("description", "")
    return f"{e['title']} {desc} {tags}"

event_texts = [get_event_text(e) for e in EVENTS]
print("Encoding event dataset to vectors...")
event_embeddings = model.encode(event_texts, convert_to_tensor=True)
print("Encoding complete.")


# --- API Models ---
class RecommendRequest(BaseModel):
    project_title: str
    interests: Optional[List[str]] = []

def get_smart_label(score: float) -> str:
    if score >= 0.50:
        return "Highly Relevant"
    elif score >= 0.30:
        return "Good Match"
    elif score >= 0.15:
        return "Potential Interest"
    else:
        return "Low Match"

# --- Endpoints ---
@app.get("/")
def root():
    return {"message": "EventConnect AI Recommendation Engine Running", "total_events": len(EVENTS)}

@app.get("/events")
def get_all_events():
    return {"events": EVENTS}

@app.post("/recommend")
def recommend(req: RecommendRequest):
    if not EVENTS:
         return {"project_title": req.project_title, "recommendations": []}

    # Encode user's project title
    # To support personalization, we inject their "interests" into the query
    enriched_query = req.project_title
    if req.interests:
        enriched_query += " " + " ".join(req.interests)

    user_embedding = model.encode(enriched_query, convert_to_tensor=True)
    
    # Calculate Cosine Similarity
    cosine_scores = util.cos_sim(user_embedding, event_embeddings)[0]
    
    # Get Top N Results
    top_results = torch.topk(cosine_scores, k=min(10, len(EVENTS)))
    
    recs = []
    for score, idx in zip(top_results[0], top_results[1]):
        score_val = score.item()
        
        # We can implement a threshold, e.g., don't show absolute junk (< 0.05)
        if score_val < 0.05:
            continue
            
        ev = EVENTS[idx]
        recs.append({
            "id": ev["id"],
            "title": ev["title"],
            "description": ev.get("description", ""),
            "type": ev.get("type", "Event"),
            "city": ev.get("city", "Online"),
            "date": ev.get("date", "TBD"),
            "link": ev.get("link", "#"),
            "tags": ev.get("tags", []),
            "score": round(score_val * 100, 1), # Percentage
            "label": get_smart_label(score_val)
        })

    return {"project_title": req.project_title, "recommendations": recs}
