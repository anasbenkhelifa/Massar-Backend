from typing import Optional
from pydantic import BaseModel


class SendMessageRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None  # if None, creates a new conversation


class MessageOut(BaseModel):
    id: str
    role: str
    content: str
    created_at: str
    metadata: Optional[dict] = None


class ConversationOut(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str


class ChatResponse(BaseModel):
    conversation_id: str
    user_message: MessageOut
    assistant_message: MessageOut


class StreamChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
