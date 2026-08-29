import asyncio

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from auth import get_current_user
from agent import run_agent

router = APIRouter(prefix="/agent", tags=["agent"])


class ChatRequest(BaseModel):
    message: str
    session_id: str


@router.post("/chat")
async def agent_chat(
    req: ChatRequest,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    user_email = current_user.get("email", "")

    async def event_stream():
        try:
            async for chunk in run_agent(req.message, req.session_id, user_email):
                if await request.is_disconnected():
                    print("[Agent] Client disconnected, stopping stream")
                    break
                yield chunk
        except asyncio.CancelledError:
            print("[Agent] Stream cancelled during shutdown")
            raise

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
