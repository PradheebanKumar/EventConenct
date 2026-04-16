from sentence_transformers import SentenceTransformer, util
import torch
from google import genai
from database import events_col
from dotenv import load_dotenv
import os

load_dotenv()

_gemini_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

print("Loading BERT model...")
bert_model = SentenceTransformer("all-MiniLM-L6-v2")
print("BERT model loaded.")

# In-memory cache
_events_cache = []
_embeddings_cache = None


def get_event_text(event: dict) -> str:
    tags = " ".join(event.get("tags", []))
    desc = event.get("description", "")
    return f"{event.get('title', '')} {desc} {tags}"


def get_label(score: float) -> str:
    if score >= 0.5:
        return "Highly Relevant"
    if score >= 0.3:
        return "Good Match"
    if score >= 0.15:
        return "Potential Interest"
    return "Low Match"


async def refresh_cache():
    global _events_cache, _embeddings_cache
    events = await events_col.find({"is_active": True}).to_list(5000)
    _events_cache = events
    if events:
        texts = [get_event_text(e) for e in events]
        _embeddings_cache = bert_model.encode(texts, convert_to_tensor=True)
    print(f"[Cache] Refreshed with {len(_events_cache)} events")


async def get_recommendations(project_title: str, interests: list = []):
    global _events_cache, _embeddings_cache

    if not _events_cache:
        await refresh_cache()

    if not _events_cache:
        return []

    query = project_title
    if interests:
        query += " " + " ".join(interests)

    query_embedding = bert_model.encode(query, convert_to_tensor=True)
    scores = util.cos_sim(query_embedding, _embeddings_cache)[0]
    top_results = torch.topk(scores, k=min(10, len(_events_cache)))

    recommendations = []
    for score, idx in zip(top_results[0], top_results[1]):
        score_val = score.item()
        if score_val < 0.05:
            continue
        event = dict(_events_cache[idx.item()])
        event["_id"] = str(event["_id"])
        event["score"] = round(score_val * 100, 1)
        event["label"] = get_label(score_val)
        recommendations.append(event)

    return recommendations


async def explain_match(project_title: str, event: dict) -> str:
    try:
        prompt = f"""
A student has a project titled: "{project_title}"

They are considering this event:
- Title: {event.get('title', '')}
- Description: {event.get('description', 'N/A')}
- Tags: {', '.join(event.get('tags', []))}
- Type: {event.get('type', '')}

In 2-3 sentences, explain specifically why this event is relevant to their project and what they could gain from participating. Be encouraging, specific, and actionable. Avoid generic phrases.
        """
        response = _gemini_client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt
        )
        return response.text
    except Exception as e:
        print(f"[Gemini] Error: {e}")
        return "This event aligns with your project's technical domain and offers an excellent opportunity to showcase your work and connect with like-minded innovators."
