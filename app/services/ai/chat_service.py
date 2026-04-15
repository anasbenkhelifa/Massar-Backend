"""
Chat service — wraps Gemini API for conversational AI.
Keeps the router clean by handling all LLM logic here.
"""
from typing import AsyncGenerator, Any
from google import genai
from google.genai import types as genai_types

from app.core.config import settings
from app.models.chat import ChatMessage

_client: genai.Client | None = None


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(api_key=settings.GEMINI_API_KEY)
    return _client


SYSTEM_PROMPT = """You are Massar, an AI academic guidance counselor for Algerian students.
You help students choose the right university major, plan their studies, and navigate
the Algerian higher education system. You are warm, encouraging, and speak the language
the student prefers (Arabic, French, or English).

When a student's profile is available, use it to personalize your answers:
- Reference their Bac stream, grades, and subjects
- Suggest majors aligned with their interests and goals
- Consider their location when mentioning universities
- Be mindful of their resources (internet, budget)

Keep responses concise but helpful. If you don't know something specific about
Algerian universities, be honest and suggest they verify with official sources.
"""


def _build_history(messages: list[ChatMessage]) -> list[genai_types.Content]:
    """Convert DB messages to Gemini Content list."""
    contents = []
    for msg in messages:
        role = "user" if msg.role == "user" else "model"
        contents.append(genai_types.Content(role=role, parts=[genai_types.Part(text=msg.content)]))
    return contents


def _build_context_prefix(user_profile: dict | None) -> str:
    if not user_profile:
        return ""
    p = user_profile.get("personal", {})
    a = user_profile.get("academic", {})
    i = user_profile.get("interests", {})
    name = p.get("full_name", "the student")
    bac = a.get("bac_stream", "unknown stream")
    avg = a.get("bac_average", "N/A")
    domains = ", ".join(i.get("domains", [])) or "not specified"
    goal = i.get("short_term_goal", "not specified")
    return (
        f"[Student profile: Name={name}, Bac={bac}, Average={avg}/20, "
        f"Interests={domains}, Goal={goal}]\n\n"
    )


async def generate_chat_response(
    user_message: str,
    history: list[ChatMessage],
    user_profile: dict | None = None,
) -> dict[str, Any]:
    """Generate a complete AI response (non-streaming)."""
    if not settings.GEMINI_API_KEY:
        return {
            "content": "AI service is not configured. Please set GEMINI_API_KEY.",
            "extra_data": {"error": "no_api_key"},
        }

    client = _get_client()
    context = _build_context_prefix(user_profile)
    contents = _build_history(history)
    contents.append(genai_types.Content(
        role="user",
        parts=[genai_types.Part(text=context + user_message)]
    ))

    response = await client.aio.models.generate_content(
        model="gemini-2.0-flash",
        contents=contents,
        config=genai_types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
    )

    return {"content": response.text, "extra_data": None}


async def stream_chat_response(
    user_message: str,
    history: list[ChatMessage],
    user_profile: dict | None = None,
) -> AsyncGenerator[str, None]:
    """Stream AI response chunks."""
    if not settings.GEMINI_API_KEY:
        yield "AI service is not configured. Please set GEMINI_API_KEY."
        return

    client = _get_client()
    context = _build_context_prefix(user_profile)
    contents = _build_history(history)
    contents.append(genai_types.Content(
        role="user",
        parts=[genai_types.Part(text=context + user_message)]
    ))

    async for chunk in await client.aio.models.generate_content_stream(
        model="gemini-2.0-flash",
        contents=contents,
        config=genai_types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
    ):
        if chunk.text:
            yield chunk.text
