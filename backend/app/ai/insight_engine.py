"""
AI Insight Engine — generates daily summaries, weekly reviews, and
monthly reports using Gemini (or OpenAI as fallback).
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from typing import Any

import structlog

from app.config import settings
from app.scoring.engine import ScoreResult

log = structlog.get_logger()


def _build_prompt(
    period: str,
    current: ScoreResult,
    previous: ScoreResult | None,
    raw_metrics: dict[str, Any],
) -> str:
    diff = {}
    if previous:
        for field in ["productivity_score", "focus_score", "learning_score", "health_score",
                      "financial_health_score", "burnout_risk_score", "overall_life_score"]:
            curr_val = getattr(current, field)
            prev_val = getattr(previous, field)
            diff[field] = round(curr_val - prev_val, 1)

    prompt = f"""You are a data-driven personal analytics AI for Life Dashboard OS.

Analyze this user's {period} performance data and generate actionable insights.

## Current Scores (0-100)
- Productivity: {current.productivity_score}
- Focus: {current.focus_score}
- Learning: {current.learning_score}
- Health: {current.health_score}
- Financial Health: {current.financial_health_score}
- Burnout Risk: {current.burnout_risk_score} ({current.burnout_risk_level})
- Overall Life Score: {current.overall_life_score}

## Changes vs Previous {period}
{json.dumps(diff, indent=2) if diff else "No previous data available."}

## Detailed Metrics
{json.dumps(raw_metrics, indent=2)}

## Instructions
Respond ONLY with a valid JSON object in this exact structure:
{{
  "title": "One catchy insight title (max 60 chars)",
  "summary": "2-3 paragraph narrative summary. Be specific — mention actual numbers. Identify what improved, what declined, and why. Use plain English, not bullet points here.",
  "highlights": ["3-5 specific positive achievements as short strings"],
  "warnings": ["2-4 specific concerns or risks as short strings"],
  "recommendations": [
    "Concrete action #1 — specific and measurable",
    "Concrete action #2",
    "Concrete action #3"
  ]
}}

Be direct, data-driven, and specific. No generic advice. Reference actual metrics."""
    return prompt


async def _call_gemini(prompt: str) -> str:
    import google.generativeai as genai
    genai.configure(api_key=settings.GEMINI_API_KEY)
    model = genai.GenerativeModel("gemini-1.5-flash")
    response = model.generate_content(prompt)
    return response.text


async def _call_openai(prompt: str) -> str:
    from openai import AsyncOpenAI
    client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=1200,
    )
    return response.choices[0].message.content


async def generate_insight(
    period: str,
    current: ScoreResult,
    previous: ScoreResult | None,
    raw_metrics: dict[str, Any],
) -> dict[str, Any]:
    prompt = _build_prompt(period, current, previous, raw_metrics)

    raw_text = ""
    try:
        if settings.AI_PROVIDER == "gemini" and settings.GEMINI_API_KEY:
            raw_text = await _call_gemini(prompt)
        elif settings.OPENAI_API_KEY:
            raw_text = await _call_openai(prompt)
        else:
            log.warning("no_ai_provider_configured")
            return _fallback_insight(current)
    except Exception as e:
        log.error("ai_insight_generation_failed", error=str(e))
        return _fallback_insight(current)

    # Extract JSON from response (handles markdown code blocks)
    try:
        raw_json = raw_text.strip()
        if "```" in raw_json:
            raw_json = raw_json.split("```")[1]
            if raw_json.startswith("json"):
                raw_json = raw_json[4:]
        return json.loads(raw_json.strip())
    except json.JSONDecodeError:
        log.warning("ai_response_not_valid_json", raw=raw_text[:200])
        return _fallback_insight(current)


def _fallback_insight(scores: ScoreResult) -> dict[str, Any]:
    return {
        "title": f"Weekly Overview — Life Score {scores.overall_life_score}",
        "summary": (
            f"Your overall life score this period is {scores.overall_life_score}/100. "
            f"Productivity: {scores.productivity_score}, Focus: {scores.focus_score}, "
            f"Learning: {scores.learning_score}, Health: {scores.health_score}. "
            f"Burnout risk is {scores.burnout_risk_level}."
        ),
        "highlights": [f"Overall score: {scores.overall_life_score}/100"],
        "warnings": [f"Burnout risk: {scores.burnout_risk_level}"] if scores.burnout_risk_score > 40 else [],
        "recommendations": ["Log more data to get personalized recommendations."],
    }
