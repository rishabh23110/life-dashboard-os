from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.ai.coach import LifeCoach
from app.core.auth import CurrentUser
from app.core.rate_limit import limiter

router = APIRouter(prefix="/chat", tags=["AI Coach"])


class ChatMessage(BaseModel):
    message: str
    context_days: int = 30


class ChatResponse(BaseModel):
    reply: str
    suggestions: list[str] | None = None


@router.post("/message", response_model=ChatResponse)
@limiter.limit("30/minute")
async def chat_with_coach(request: Request, body: ChatMessage, current_user: CurrentUser):
    coach = LifeCoach(current_user)
    reply, suggestions = await coach.answer(body.message, body.context_days)
    return ChatResponse(reply=reply, suggestions=suggestions)


@router.post("/stream")
@limiter.limit("10/minute")
async def stream_chat(request: Request, body: ChatMessage, current_user: CurrentUser):
    coach = LifeCoach(current_user)

    async def generate():
        async for chunk in coach.stream_answer(body.message, body.context_days):
            yield f"data: {chunk}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")
