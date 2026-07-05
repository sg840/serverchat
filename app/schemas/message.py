from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


class MessageCreate(BaseModel):
    sender_id: UUID
    receiver_id: UUID
    content: str = Field(..., min_length=1, max_length=4000)
    listing_id: Optional[UUID] = None

    @model_validator(mode="after")
    def sender_cannot_message_self(self) -> "MessageCreate":
        if self.sender_id == self.receiver_id:
            raise ValueError("sender_id and receiver_id must be different users")
        return self


class ParticipantInfo(BaseModel):
    id: UUID
    full_name: str
    avatar_url: Optional[str]

    model_config = {"from_attributes": True}


class ListingInfo(BaseModel):
    id: UUID
    title: str

    model_config = {"from_attributes": True}


class MessageOut(BaseModel):
    id: UUID
    sender_id: UUID
    receiver_id: UUID
    listing_id: Optional[UUID]
    content: str
    read_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationOut(BaseModel):
    """One row per conversation partner — powers the sidebar list."""

    participant: ParticipantInfo
    listing: Optional[ListingInfo] = None
    last_message: MessageOut
    unread_count: int
