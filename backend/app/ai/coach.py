"""Life Coach AI — RAG-based chatbot using user's MongoDB analytics data."""
from __future__ import annotations

from datetime import date, timedelta
from typing import AsyncGenerator

import structlog

from app.config import settings
from app.models.user import User

log = structlog.get_logger()

SYSTEM_PROMPT = """You are a personal life analytics coach for Life Dashboard OS.
You have access to the user's real data: productivity scores, coding activity, fitness metrics,
finances, and AI-generated insights.

Be direct, data-driven, and specific — always reference real numbers from the user's data.
Keep responses under 200 words. End each response with 1-2 specific action items."""


async def _build_context(user: User, context_days: int) -> str:
    from app.models.scores import UserScore, Insight, ScorePeriod
    from app.models.activity import GitHubActivity, FitnessRecord

    today = date.today()
    start = today - timedelta(days=context_days)

    scores = await UserScore.find(
        UserScore.user_id == user.id,
        UserScore.period == ScorePeriod.WEEKLY,
    ).sort(-UserScore.period_start).limit(4).to_list()

    insights = await Insight.find(
        Insight.user_id == user.id
    ).sort(-Insight.created_at).limit(3).to_list()

    github = await GitHubActivity.find(
        GitHubActivity.user_id == user.id,
        GitHubActivity.activity_date >= start,
    ).to_list()

    fitness = await FitnessRecord.find(
        FitnessRecord.user_id == user.id,
        FitnessRecord.record_date >= start,
    ).to_list()

    def avg(vals, key):
        vals = [getattr(v, key) for v in vals if getattr(v, key) is not None]
        return round(sum(vals) / len(vals), 1) if vals else None

    parts = [f"User: {user.full_name} | Timezone: {user.timezone}", "", "=== WEEKLY SCORES ==="]
    for s in scores:
        parts.append(
            f"{s.period_start}: Overall={s.overall_life_score} Productivity={s.productivity_score} "
            f"Focus={s.focus_score} Learning={s.learning_score} Health={s.health_score} "
            f"Burnout={s.burnout_risk_score}({s.burnout_risk_level.value})"
        )
    if insights:
        parts.append("\n=== RECENT INSIGHTS ===")
        for i in insights:
            parts.append(f"[{i.period_start}] {i.title}: {i.summary[:300]}")
    if github:
        parts.append(f"\n=== GITHUB ({context_days}d) ===")
        parts.append(f"Commits: {sum(g.commits for g in github)} | Coding hrs: {round(sum(g.coding_hours_estimate for g in github), 1)}")
    if fitness:
        parts.append(f"\n=== FITNESS ({context_days}d) ===")
        parts.append(f"Avg sleep: {avg(fitness, 'sleep_hours')}h | Avg steps: {avg(fitness, 'steps')} | Workout days: {len([f for f in fitness if f.workout_duration_minutes])}")

    return "\n".join(parts)


class LifeCoach:
    def __init__(self, user: User):
        self.user = user

    async def answer(self, question: str, context_days: int = 30) -> tuple[str, list[str]]:
        context = await _build_context(self.user, context_days)
        full_prompt = f"{SYSTEM_PROMPT}\n\n## USER DATA CONTEXT\n{context}\n\n## QUESTION\n{question}"

        try:
            if settings.AI_PROVIDER == "gemini" and settings.GEMINI_API_KEY:
                reply = await self._gemini(full_prompt)
            elif settings.OPENAI_API_KEY:
                reply = await self._openai(full_prompt)
            else:
                reply = "No AI provider configured. Please set GEMINI_API_KEY or OPENAI_API_KEY in your .env."
        except Exception as e:
            log.error("coach_error", error=str(e))
            reply = "I encountered an error. Please try again."

        suggestions = [
            "How is my burnout risk trending?",
            "What should I focus on this week?",
            "How does my sleep affect my productivity?",
        ]
        return reply, suggestions

    async def stream_answer(self, question: str, context_days: int = 30) -> AsyncGenerator[str, None]:
        if settings.AI_PROVIDER == "openai" and settings.OPENAI_API_KEY:
            context = await _build_context(self.user, context_days)
            full_prompt = f"{SYSTEM_PROMPT}\n\n## USER DATA CONTEXT\n{context}\n\n## QUESTION\n{question}"
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
            async with client.chat.completions.stream(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": full_prompt}],
            ) as stream:
                async for chunk in stream:
                    if chunk.choices[0].delta.content:
                        yield chunk.choices[0].delta.content
        else:
            reply, _ = await self.answer(question, context_days)
            yield reply

    async def _gemini(self, prompt: str) -> str:
        import google.generativeai as genai
        genai.configure(api_key=settings.GEMINI_API_KEY)
        model = genai.GenerativeModel("gemini-1.5-flash")
        response = model.generate_content(prompt)
        return response.text

    async def _openai(self, prompt: str) -> str:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.8,
            max_tokens=600,
        )
        return response.choices[0].message.content
