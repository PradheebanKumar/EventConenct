from sentence_transformers import SentenceTransformer, util
import torch
from google import genai
from langchain_groq import ChatGroq
from database import events_col
from dotenv import load_dotenv
import os

load_dotenv()

_gemini_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
_pitch_fallback_llm = ChatGroq(
    model="openai/gpt-oss-20b",
    api_key=os.getenv("GROQ"),
    temperature=0.4,
)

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


async def semantic_search(query: str, filters: dict = {}, top_k: int = 30) -> list:
    """BERT semantic search over all events. Filters (type/mode/org_category) applied after ranking."""
    global _events_cache, _embeddings_cache

    if not _events_cache:
        await refresh_cache()

    if not _events_cache:
        return []

    query_embedding = bert_model.encode(query, convert_to_tensor=True)
    scores = util.cos_sim(query_embedding, _embeddings_cache)[0]
    top_results = torch.topk(scores, k=min(top_k * 3, len(_events_cache)))

    results = []
    for score, idx in zip(top_results[0], top_results[1]):
        score_val = score.item()
        if score_val < 0.05:
            continue
        event = dict(_events_cache[idx.item()])

        # Apply hard filters after semantic ranking
        if not event.get("is_active", True):
            continue
        if filters.get("type") and filters["type"].lower() not in event.get("type", "").lower():
            continue
        if filters.get("mode") and filters["mode"].lower() not in event.get("mode", "").lower():
            continue
        if filters.get("org_category") and filters["org_category"].lower() not in (event.get("organizer_category") or "").lower():
            continue

        event["_id"] = str(event["_id"])
        event["score"] = round(score_val * 100, 1)
        event["label"] = get_label(score_val)
        results.append(event)

        if len(results) >= top_k:
            break

    return results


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
        event_type = event.get('type', 'event')
        event_title = event.get('title', '')
        tags = ', '.join(event.get('tags', []))
        description = event.get('description', '')

        prompt = f"""
You are a hackathon mentor helping a student pitch their project to a competition.

Student's project: "{project_title}"
Event: "{event_title}" ({event_type})
Event focus: {description[:200]}
Event tags: {tags}

Give the student 3 specific, practical things:

1. **Pitch angle** — In one sentence, how should they frame "{project_title}" specifically for "{event_title}"? What aspect should they highlight?

2. **What to build/show** — What feature or demo would impress the judges at this specific event given its theme?

3. **How to title it** — Suggest a sharper, more compelling project title they could use when submitting to this event.

Be direct, specific, and actionable. No generic advice. Talk directly to the student as "you".
        """
        response = _gemini_client.models.generate_content(
            model="gemini-flash-latest",
            contents=prompt
        )
        return response.text
    except Exception as e:
        print(f"[Pitch AI] Primary error type: {type(e).__name__}")
        print(f"[Pitch AI] Primary error detail: {e}")
        try:
            response = _pitch_fallback_llm.invoke(prompt)
            return response.content if isinstance(response.content, str) else str(response.content)
        except Exception as fallback_error:
            print(f"[Pitch AI] Fallback error type: {type(fallback_error).__name__}")
            print(f"[Pitch AI] Fallback error detail: {fallback_error}")
            return f"[Pitch AI error: {type(fallback_error).__name__}: {str(fallback_error)[:200]}]"
