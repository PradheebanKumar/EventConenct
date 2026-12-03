import os
import json
import uuid
import asyncio
from typing import AsyncGenerator
from dotenv import load_dotenv

load_dotenv()

# LangSmith tracing — configure before LangChain imports, but keep it optional.
_langsmith_api_key = os.getenv("LANGSMITH", "").strip()
if _langsmith_api_key:
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_ENDPOINT"] = "https://api.smith.langchain.com"
    os.environ["LANGCHAIN_API_KEY"] = _langsmith_api_key
    os.environ["LANGCHAIN_PROJECT"] = "EventConnect-Agent"
else:
    os.environ["LANGCHAIN_TRACING_V2"] = "false"

from langchain_groq import ChatGroq
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

from database import events_col, users_col, agent_sessions_col
from recommender import semantic_search, explain_match

# ── Models ─────────────────────────────────────────────────────────────────────
router_llm = ChatGroq(
    model="openai/gpt-oss-20b",
    api_key=os.getenv("GROQ"),
    temperature=0,
)
executor_llm = ChatGoogleGenerativeAI(
    model="gemini-flash-latest",
    google_api_key=os.getenv("GEMINI_API_KEY"),
    temperature=0.4,
)
fallback_executor_llm = ChatGroq(
    model="openai/gpt-oss-20b",
    api_key=os.getenv("GROQ"),
    temperature=0.4,
)

_sessions: dict[str, list] = {}
ROUTER_TIMEOUT_SECONDS = 20
EXECUTOR_CHUNK_TIMEOUT_SECONDS = 30


def _log_agent_issue(stage: str, error: Exception) -> None:
    print(f"[EventConnect-Agent] {stage}: {type(error).__name__}: {str(error)[:200]}")


def _is_quota_error(error: Exception) -> bool:
    text = str(error).upper()
    return "429" in text or "RESOURCE_EXHAUSTED" in text or "QUOTA" in text


def _is_retryable_executor_error(error: Exception) -> bool:
    return isinstance(error, TimeoutError) or _is_quota_error(error)


async def _invoke_router(prompt: str) -> str:
    response = await asyncio.wait_for(
        asyncio.to_thread(router_llm.invoke, prompt),
        timeout=ROUTER_TIMEOUT_SECONDS,
    )
    return response.content.strip()


async def _stream_executor_chunks(messages: list) -> AsyncGenerator[str, None]:
    response = await asyncio.wait_for(
        asyncio.to_thread(executor_llm.invoke, messages),
        timeout=EXECUTOR_CHUNK_TIMEOUT_SECONDS,
    )
    raw = response.content
    text = "".join(
        part.get("text", "") if isinstance(part, dict) else str(part)
        for part in raw
    ) if isinstance(raw, list) else (raw or "")

    if text:
        yield text


async def _invoke_fallback_executor(messages: list) -> str:
    response = await asyncio.wait_for(
        asyncio.to_thread(fallback_executor_llm.invoke, messages),
        timeout=EXECUTOR_CHUNK_TIMEOUT_SECONDS,
    )
    raw = response.content
    return "".join(
        part.get("text", "") if isinstance(part, dict) else str(part)
        for part in raw
    ) if isinstance(raw, list) else (raw or "")


def _serialize_history(history: list) -> list:
    """Convert LangChain message objects to plain dicts for MongoDB storage."""
    out = []
    for msg in history:
        if isinstance(msg, HumanMessage):
            out.append({"role": "human", "content": msg.content})
        elif isinstance(msg, AIMessage):
            out.append({"role": "ai", "content": msg.content})
    return out

def _deserialize_history(raw: list) -> list:
    """Restore LangChain message objects from MongoDB dicts."""
    out = []
    for item in raw:
        if item.get("role") == "human":
            out.append(HumanMessage(content=item["content"]))
        elif item.get("role") == "ai":
            out.append(AIMessage(content=item["content"]))
    return out

async def _load_session(session_id: str) -> list:
    """Load session history from MongoDB if not already in memory cache."""
    if session_id in _sessions:
        return _sessions[session_id]
    doc = await agent_sessions_col.find_one({"session_id": session_id})
    if doc and doc.get("history"):
        _sessions[session_id] = _deserialize_history(doc["history"])
    else:
        _sessions[session_id] = []
    return _sessions[session_id]

async def _save_session(session_id: str, history: list, user_email: str) -> None:
    """Persist session history to MongoDB."""
    await agent_sessions_col.update_one(
        {"session_id": session_id},
        {"$set": {
            "session_id": session_id,
            "user_email": user_email,
            "history": _serialize_history(history),
        }},
        upsert=True,
    )

# ── Tools ──────────────────────────────────────────────────────────────────────
AVAILABLE_TOOLS = [
    "search_hackathons",
    "check_deadlines",
    "get_saved_events",
    "get_user_projects",
    "get_pitch_advice",
    "get_profile",
    "add_project",
]
DIRECT_RESPONSE_TOOLS = {
    "get_profile",
    "get_saved_events",
    "check_deadlines",
    "get_user_projects",
}

ROUTER_PROMPT = """You are a routing assistant for an event recommendation app.
Given the user's question, choose which tools to call.

Tools available:
- search_hackathons: Find hackathons/competitions by topic using semantic AI search
- check_deadlines: Find events whose registration deadlines are coming soon
- get_saved_events: Retrieve the user's bookmarked/saved events
- get_user_projects: Compare user's projects to see which fits the most hackathons
- get_pitch_advice: Generate AI pitch advice for a specific project and matching event
- get_profile: Get the user's full profile — name, college, department, all projects, notification settings
- add_project: Add a new project to the user's profile (use when user says "add project", "save my project", "create project")

User question: {question}

Reply with ONLY a valid JSON array of tool names. Example: ["search_hackathons", "check_deadlines"]
Choose 0-3 most relevant tools.
For greetings like "hi" or "hello", use [].
For profile questions, use ["get_profile"].
For project-related questions like "what is my current project" or "give me my projects", use ["get_profile"].
If unsure, use ["search_hackathons"]."""


# ── Helper: fetch user profile ─────────────────────────────────────────────────
async def _fetch_user(user_email: str) -> dict:
    if not user_email:
        return {}
    user = await users_col.find_one({"email": user_email})
    return user or {}


# ── Tool implementations ────────────────────────────────────────────────────────

async def _tool_search_hackathons(user_question: str) -> str:
    try:
        query = (
            await _invoke_router(
                f"Extract the main search topic from this question in 3-5 words. Reply with ONLY the keywords.\nQuestion: {user_question}"
            )
        ).strip('"')
    except Exception as e:
        _log_agent_issue("search topic extraction failed", e)
        query = user_question

    results = await semantic_search(query, top_k=5)
    if not results:
        return "No hackathons found for this topic right now."

    lines = []
    for i, e in enumerate(results, 1):
        desc = (e.get("description") or "")[:250]
        lines.append(
            f"{i}. {e.get('title', 'Unknown')}\n"
            f"   Type: {e.get('type','N/A')} | Mode: {e.get('mode','N/A')} | Match: {e.get('score',0)}%\n"
            f"   Organizer: {e.get('organizer','N/A')} ({e.get('organizer_category','N/A')})\n"
            f"   Deadline: {e.get('registration_deadline','N/A')}\n"
            f"   About: {desc}\n"
            f"   Link: {e.get('registration_link','N/A')}"
        )
    return "\n\n".join(lines)


async def _tool_check_deadlines() -> str:
    from datetime import datetime, timedelta
    today = datetime.utcnow()
    cutoff = today + timedelta(days=30)
    events = await events_col.find({
        "is_active": True,
        "registration_deadline": {
            "$gte": today.strftime("%Y-%m-%d"),
            "$lte": cutoff.strftime("%Y-%m-%d"),
        }
    }).sort("registration_deadline", 1).to_list(10)

    if not events:
        return "No events with deadlines in the next 30 days."

    lines = []
    for e in events:
        deadline = e.get("registration_deadline", "N/A")
        try:
            from datetime import datetime
            days_left = (datetime.strptime(deadline, "%Y-%m-%d") - today).days
            urgency = "🔴 URGENT" if days_left <= 3 else "🟡 Soon" if days_left <= 7 else "🟢"
        except Exception:
            days_left, urgency = "?", ""
        lines.append(
            f"{urgency} {e.get('title','Unknown')} — Deadline: {deadline} ({days_left} days left)\n"
            f"   Link: {e.get('registration_link','N/A')}"
        )
    return "\n".join(lines)


async def _tool_get_saved_events(user_email: str) -> str:
    if not user_email:
        return "User not logged in."
    user = await _fetch_user(user_email)
    if not user or not user.get("saved_events"):
        return "You have no saved events yet."

    from bson import ObjectId
    from datetime import datetime
    ids = [ObjectId(i) for i in user["saved_events"]]
    events = await events_col.find({"_id": {"$in": ids}}).to_list(20)
    today = datetime.utcnow().strftime("%Y-%m-%d")

    lines = []
    for e in events:
        deadline = e.get("registration_deadline", "N/A")
        status = "✅ Active" if str(deadline) >= today else "❌ Passed"
        lines.append(f"• {e.get('title','Unknown')} — Deadline: {deadline} {status}\n  Link: {e.get('registration_link','N/A')}")
    return "\n".join(lines) if lines else "No saved events found."


async def _tool_get_user_projects(user_email: str) -> str:
    if not user_email:
        return "User not logged in."
    user = await _fetch_user(user_email)
    if not user or not user.get("projects"):
        return "No projects found. You can add projects via Profile page or by telling me: 'Add my project <title> with interests <topics>'."

    projects = user["projects"][:3]
    results = []
    for proj in projects:
        title = proj.get("title", "")
        interests = proj.get("interests", [])
        query = title + " " + " ".join(interests)
        matches = await semantic_search(query, top_k=5)
        avg = round(sum(m.get("score", 0) for m in matches) / len(matches), 1) if matches else 0
        top = matches[0].get("title", "None") if matches else "None"
        results.append({"project": title, "interests": interests, "count": len(matches), "avg": avg, "top": top})

    results.sort(key=lambda x: x["avg"], reverse=True)
    medals = ["🥇", "🥈", "🥉"]
    lines = []
    for i, r in enumerate(results):
        m = medals[i] if i < 3 else f"{i+1}."
        lines.append(
            f"{m} {r['project']} (Interests: {', '.join(r['interests']) if r['interests'] else 'None'})\n"
            f"   Matching events: {r['count']} | Avg score: {r['avg']}% | Top match: {r['top']}"
        )
    return "\n".join(lines)


async def _tool_get_pitch_advice(user_email: str, user_question: str) -> str:
    project_title = ""
    if user_email:
        user = await _fetch_user(user_email)
        if user and user.get("projects"):
            project_title = user["projects"][0].get("title", "")

    if not project_title:
        try:
            project_title = (
                await _invoke_router(
                    f"Extract the project name from this question in 3-5 words. Reply with ONLY the project name.\nQuestion: {user_question}"
                )
            ).strip('"')
        except Exception as e:
            _log_agent_issue("project title extraction failed", e)
            return "Please add a project to your profile first to get pitch advice."

    matches = await semantic_search(project_title, top_k=1)
    if not matches:
        return f"No matching events found for '{project_title}' right now."

    advice = await explain_match(project_title, matches[0])
    return f"Pitch advice for **{project_title}** → **{matches[0].get('title','')}**:\n\n{advice}"


async def _tool_get_profile(user_email: str) -> str:
    if not user_email:
        return "User not logged in."
    user = await _fetch_user(user_email)
    if not user:
        return "Profile not found."

    projects = user.get("projects", [])
    saved = user.get("saved_events", [])
    prefs = user.get("notification_prefs", {})

    proj_lines = []
    for p in projects:
        interests = ", ".join(p.get("interests", [])) or "No interests set"
        proj_lines.append(f"  • {p.get('title','Unnamed')} — Interests: {interests}")

    notif_on = [k for k, v in prefs.items() if v]

    return (
        f"Name: {user.get('name','N/A')}\n"
        f"Email: {user.get('email','N/A')}\n"
        f"College: {user.get('college','N/A')}\n"
        f"Department: {user.get('department','N/A')}\n"
        f"Projects ({len(projects)}):\n" +
        ("\n".join(proj_lines) if proj_lines else "  No projects added yet") + "\n"
        f"Saved events: {len(saved)}\n"
        f"Notifications enabled: {', '.join(notif_on) if notif_on else 'None'}"
    )


async def _tool_add_project(user_email: str, user_question: str) -> str:
    if not user_email:
        return "User not logged in — cannot add project."

    # Extract project title and interests from the question using Groq
    try:
        raw = await _invoke_router(
            f"""Extract the project title and interests/technologies from this message.
Reply with ONLY a JSON object like: {{"title": "Project Name", "interests": ["ML", "IoT", "Web"]}}
If no interests are mentioned, use an empty array.
Message: {user_question}"""
        )
        start, end = raw.find("{"), raw.rfind("}") + 1
        if start != -1 and end > start:
            extracted = json.loads(raw[start:end])
            title = extracted.get("title", "").strip()
            interests = extracted.get("interests", [])
        else:
            return "I couldn't understand the project details. Try: 'Add my project Smart Irrigation with interests IoT, ML, Python'"
    except Exception as e:
        _log_agent_issue("project extraction failed", e)
        return f"Error extracting project details: {str(e)[:100]}"

    if not title:
        return "Please tell me the project title. Example: 'Add my project Smart Irrigation with interests IoT, ML'"

    # Check if project already exists
    user = await _fetch_user(user_email)
    existing = [p.get("title","").lower() for p in user.get("projects", [])]
    if title.lower() in existing:
        return f"You already have a project named '{title}' in your profile."

    new_project = {
        "id": str(uuid.uuid4()),
        "title": title,
        "interests": interests,
    }

    await users_col.update_one(
        {"email": user_email},
        {"$push": {"projects": new_project}}
    )

    interests_str = ", ".join(interests) if interests else "no specific interests"
    return f"✅ Project added successfully!\n\nTitle: {title}\nInterests: {interests_str}\n\nYou can now ask me to find hackathons for this project."


async def _run_tool(tool_name: str, user_question: str, user_email: str) -> str:
    try:
        if tool_name == "search_hackathons":
            return await _tool_search_hackathons(user_question)
        elif tool_name == "check_deadlines":
            return await _tool_check_deadlines()
        elif tool_name == "get_saved_events":
            return await _tool_get_saved_events(user_email)
        elif tool_name == "get_user_projects":
            return await _tool_get_user_projects(user_email)
        elif tool_name == "get_pitch_advice":
            return await _tool_get_pitch_advice(user_email, user_question)
        elif tool_name == "get_profile":
            return await _tool_get_profile(user_email)
        elif tool_name == "add_project":
            return await _tool_add_project(user_email, user_question)
        else:
            return f"Unknown tool: {tool_name}"
    except Exception as e:
        return f"Tool error ({tool_name}): {str(e)[:200]}"


def _strip_tool_label(tool_name: str, result: str) -> str:
    prefix = f"[{tool_name}]\n"
    if result.startswith(prefix):
        return result[len(prefix):].strip()
    return result.strip()


def _build_direct_answer(
    needed_tools: list[str],
    tool_results: list[tuple[str, str]],
    user_question: str,
) -> str | None:
    lowered_question = user_question.lower().strip()

    if len(tool_results) != 1:
        return None

    tool_name, result = tool_results[0]
    clean_result = _strip_tool_label(tool_name, result)

    if tool_name not in DIRECT_RESPONSE_TOOLS:
        return None

    if tool_name == "get_profile" and (
        "current project" in lowered_question
        or "my project" in lowered_question
        or "project title" in lowered_question
    ):
        lines = clean_result.splitlines()
        project_lines = [line.strip() for line in lines if line.strip().startswith("•")]
        if not project_lines:
            return "You do not have any projects added yet."
        titles = [line.replace("•", "", 1).split("—", 1)[0].strip() for line in project_lines]
        if len(titles) == 1:
            return f"Your current project is {titles[0]}."
        return "Your current projects are: " + ", ".join(titles) + "."

    if tool_name == "get_profile" and (
        "my profile" in lowered_question
        or "show profile" in lowered_question
        or "show my profile" in lowered_question
        or "my details" in lowered_question
        or "my information" in lowered_question
    ):
        return clean_result

    if tool_name in {"get_saved_events", "check_deadlines", "get_user_projects"} and needed_tools == [tool_name]:
        return clean_result

    return None


# ── Build personalised system prompt ───────────────────────────────────────────
async def _build_system_prompt(user_email: str) -> str:
    user = await _fetch_user(user_email)

    if not user:
        return (
            "You are EventConnect AI — a smart assistant helping engineering students "
            "find hackathons and competitions. Be friendly, specific, and helpful."
        )

    name = user.get("name", "there")
    first_name = name.split()[0]
    college = user.get("college", "")
    dept = user.get("department", "")
    projects = user.get("projects", [])
    saved_count = len(user.get("saved_events", []))

    proj_summary = ""
    if projects:
        proj_lines = []
        for p in projects:
            interests = ", ".join(p.get("interests", [])) or "no specific interests"
            proj_lines.append(f"  - {p.get('title','Unnamed')} (interests: {interests})")
        proj_summary = "Their projects:\n" + "\n".join(proj_lines)
    else:
        proj_summary = "They have no projects added yet."

    return f"""You are EventConnect AI — a personal hackathon assistant for {name}.

User profile:
- Name: {name} (address them as "{first_name}")
- College: {college}
- Department: {dept}
- Saved events: {saved_count}
- {proj_summary}

You already know this user personally. When they say "my project", refer to their actual project titles.
When suggesting hackathons, relate them to their real projects and interests.
If they have no projects, gently suggest adding one.
Be warm, encouraging, and specific. Use their first name occasionally.

Use the tool results below to give a clear, formatted, helpful answer.
Always mention deadlines and links for events."""


# ── Main agent function ─────────────────────────────────────────────────────────
async def run_agent(
    user_question: str,
    session_id: str,
    user_email: str = "",
) -> AsyncGenerator[str, None]:

    history = await _load_session(session_id)

    # ── Step 1: Router (Groq) picks tools ──────────────────────────────────────
    try:
        raw = await _invoke_router(ROUTER_PROMPT.format(question=user_question))
        start, end = raw.find("["), raw.rfind("]") + 1
        if start != -1 and end > start:
            needed_tools = json.loads(raw[start:end])
            needed_tools = [t for t in needed_tools if t in AVAILABLE_TOOLS]
        else:
            needed_tools = ["search_hackathons"]
    except Exception as e:
        _log_agent_issue("tool routing failed", e)
        needed_tools = ["search_hackathons"]

    if not needed_tools:
        needed_tools = ["search_hackathons"]

    yield f"data: {json.dumps({'type': 'tools', 'tools': needed_tools})}\n\n"

    # ── Step 2: Execute tools ───────────────────────────────────────────────────
    tool_results = []
    for tool_name in needed_tools:
        result = await _run_tool(tool_name, user_question, user_email)
        tool_results.append((tool_name, result))

    direct_answer = _build_direct_answer(needed_tools, tool_results, user_question)
    if direct_answer:
        full_response = direct_answer
        yield f"data: {json.dumps({'type': 'text', 'text': direct_answer})}\n\n"
        _sessions[session_id].append(HumanMessage(content=user_question))
        _sessions[session_id].append(AIMessage(content=full_response))
        if len(_sessions[session_id]) > 10:
            _sessions[session_id] = _sessions[session_id][-10:]
        await _save_session(session_id, _sessions[session_id], user_email)
        yield f"data: {json.dumps({'type': 'done'})}\n\n"
        return

    tool_context = "\n\n---\n\n".join(
        f"[{tool_name}]\n{result}" for tool_name, result in tool_results
    )

    # ── Step 3: Build personalised system prompt ────────────────────────────────
    system_content = await _build_system_prompt(user_email)

    messages = [SystemMessage(content=system_content)]
    for msg in history[-6:]:
        messages.append(msg)
    messages.append(HumanMessage(
        content=f"User question: {user_question}\n\nTool results:\n{tool_context}\n\nAnswer the user."
    ))

    # ── Step 4: Stream response from Gemini ────────────────────────────────────
    full_response = ""
    try:
        async for text in _stream_executor_chunks(messages):
            full_response += text
            yield f"data: {json.dumps({'type': 'text', 'text': text})}\n\n"
    except Exception as e:
        _log_agent_issue("response generation failed", e)
        if _is_retryable_executor_error(e):
            notice = "Primary AI model is unavailable. Switching to backup model...\n\n"
            full_response += notice
            yield f"data: {json.dumps({'type': 'text', 'text': notice})}\n\n"
            try:
                fallback_text = await _invoke_fallback_executor(messages)
                if fallback_text:
                    full_response += fallback_text
                    yield f"data: {json.dumps({'type': 'text', 'text': fallback_text})}\n\n"
                else:
                    full_response += "Backup model returned an empty response."
                    yield f"data: {json.dumps({'type': 'text', 'text': 'Backup model returned an empty response.'})}\n\n"
            except Exception as fallback_error:
                _log_agent_issue("fallback response generation failed", fallback_error)
                raw_tool_fallback = "I could not use the AI model, so here is the direct result:\n\n" + tool_context
                full_response += raw_tool_fallback
                yield f"data: {json.dumps({'type': 'text', 'text': raw_tool_fallback})}\n\n"
        else:
            err = f"Error generating response: {str(e)[:150]}"
            full_response = err
            yield f"data: {json.dumps({'type': 'text', 'text': err})}\n\n"

    # ── Step 5: Save to memory ──────────────────────────────────────────────────
    _sessions[session_id].append(HumanMessage(content=user_question))
    _sessions[session_id].append(AIMessage(content=full_response))
    if len(_sessions[session_id]) > 10:
        _sessions[session_id] = _sessions[session_id][-10:]
    await _save_session(session_id, _sessions[session_id], user_email)

    yield f"data: {json.dumps({'type': 'done'})}\n\n"
