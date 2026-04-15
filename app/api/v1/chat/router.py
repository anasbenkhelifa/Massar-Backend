import uuid
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import json

from app.api.deps import get_current_user, get_db
from app.api.v1.chat.schemas import SendMessageRequest, ChatResponse, MessageOut, ConversationOut
from app.core.exceptions import NotFound, Forbidden
from app.models.user import User
from app.models.chat import ChatConversation, ChatMessage
from app.models.onboarding_session import OnboardingSession
from app.services.ai.chat_service import generate_chat_response, stream_chat_response

router = APIRouter(prefix="/chat", tags=["AI Chat"])


async def _get_or_create_conversation(
    user: User, conversation_id: str | None, db: AsyncSession
) -> ChatConversation:
    if conversation_id:
        result = await db.execute(
            select(ChatConversation).where(
                ChatConversation.id == conversation_id,
                ChatConversation.user_id == user.id,
            )
        )
        conv = result.scalar_one_or_none()
        if not conv:
            raise NotFound("Conversation")
        return conv
    else:
        # Snapshot the user profile for context
        sess_result = await db.execute(
            select(OnboardingSession)
            .where(OnboardingSession.user_id == user.id)
            .order_by(OnboardingSession.created_at.desc())
        )
        session = sess_result.scalar_one_or_none()
        snapshot = None
        if session and session.is_complete:
            snapshot = {
                "personal": session.step_1_data,
                "academic": session.step_2_data,
                "interests": session.step_3_data,
                "location": session.step_4_data,
                "preferences": session.step_5_data,
            }

        conv = ChatConversation(user_id=user.id, context=snapshot)
        db.add(conv)
        await db.flush()
        return conv


@router.get("/conversations", response_model=list[ConversationOut])
async def list_conversations(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all chat conversations for the current user."""
    result = await db.execute(
        select(ChatConversation)
        .where(ChatConversation.user_id == user.id)
        .order_by(ChatConversation.updated_at.desc())
    )
    convs = result.scalars().all()
    return [
        ConversationOut(
            id=c.id,
            title=c.title,
            created_at=c.created_at.isoformat(),
            updated_at=c.updated_at.isoformat(),
        )
        for c in convs
    ]


@router.get("/conversations/{conversation_id}/messages")
async def get_messages(
    conversation_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Fetch the full message history for a conversation."""
    conv_result = await db.execute(
        select(ChatConversation).where(
            ChatConversation.id == conversation_id,
            ChatConversation.user_id == user.id,
        )
    )
    conv = conv_result.scalar_one_or_none()
    if not conv:
        raise NotFound("Conversation")

    msg_result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.conversation_id == conversation_id)
        .order_by(ChatMessage.created_at.asc())
    )
    messages = msg_result.scalars().all()
    return [
        {
            "id": m.id,
            "role": m.role,
            "content": m.content,
            "metadata": m.metadata,
            "created_at": m.created_at.isoformat(),
        }
        for m in messages
    ]


@router.post("/send", response_model=ChatResponse)
async def send_message(
    body: SendMessageRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Send a message and get a response from the AI.
    Use this for simple request/response. For streaming, use POST /chat/stream.
    """
    conv = await _get_or_create_conversation(user, body.conversation_id, db)

    # Fetch conversation history for context
    hist_result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.conversation_id == conv.id)
        .order_by(ChatMessage.created_at.asc())
    )
    history = hist_result.scalars().all()

    # Save user message
    user_msg = ChatMessage(conversation_id=conv.id, role="user", content=body.message)
    db.add(user_msg)
    await db.flush()

    # Call AI service
    ai_reply = await generate_chat_response(
        user_message=body.message,
        history=history,
        user_profile=conv.context,
    )

    # Save assistant message
    assistant_msg = ChatMessage(
        conversation_id=conv.id,
        role="assistant",
        content=ai_reply["content"],
        extra_data=ai_reply.get("metadata"),
    )
    db.add(assistant_msg)

    # Update conversation title from first message
    if len(history) == 0:
        conv.title = body.message[:60] + ("..." if len(body.message) > 60 else "")

    await db.commit()
    await db.refresh(user_msg)
    await db.refresh(assistant_msg)

    return ChatResponse(
        conversation_id=conv.id,
        user_message=MessageOut(
            id=user_msg.id, role="user", content=user_msg.content,
            created_at=user_msg.created_at.isoformat(),
        ),
        assistant_message=MessageOut(
            id=assistant_msg.id, role="assistant", content=assistant_msg.content,
            created_at=assistant_msg.created_at.isoformat(),
            metadata=assistant_msg.extra_data,
        ),
    )


@router.post("/stream")
async def stream_message(
    body: SendMessageRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Stream the AI response as Server-Sent Events (SSE).
    Frontend reads chunks as they arrive for a typewriter effect.

    SSE format:
        data: {"chunk": "hello "}
        data: {"chunk": "world"}
        data: {"chunk": "", "done": true, "message_id": "uuid"}
    """
    conv = await _get_or_create_conversation(user, body.conversation_id, db)

    hist_result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.conversation_id == conv.id)
        .order_by(ChatMessage.created_at.asc())
    )
    history = hist_result.scalars().all()

    user_msg = ChatMessage(conversation_id=conv.id, role="user", content=body.message)
    db.add(user_msg)
    await db.commit()
    await db.refresh(user_msg)

    async def event_generator():
        full_response = []
        async for chunk in stream_chat_response(
            user_message=body.message,
            history=history,
            user_profile=conv.context,
        ):
            full_response.append(chunk)
            yield f"data: {json.dumps({'chunk': chunk})}\n\n"

        # Save complete response to DB
        complete_text = "".join(full_response)
        assistant_msg = ChatMessage(
            conversation_id=conv.id, role="assistant", content=complete_text
        )
        db.add(assistant_msg)
        if len(history) == 0:
            conv.title = body.message[:60]
        await db.commit()
        await db.refresh(assistant_msg)

        yield f"data: {json.dumps({'chunk': '', 'done': True, 'message_id': assistant_msg.id, 'conversation_id': conv.id})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.delete("/conversations/{conversation_id}", status_code=204)
async def delete_conversation(
    conversation_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a conversation and all its messages."""
    result = await db.execute(
        select(ChatConversation).where(
            ChatConversation.id == conversation_id,
            ChatConversation.user_id == user.id,
        )
    )
    conv = result.scalar_one_or_none()
    if not conv:
        raise NotFound("Conversation")
    await db.delete(conv)
    await db.commit()
