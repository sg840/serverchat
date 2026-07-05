from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.database import get_db
from ..schemas.message import ConversationOut, MessageCreate, MessageOut
from ..services import message as message_service
from ..websockets.manager import user_manager

router = APIRouter(prefix="/messages", tags=["Messages"])


@router.post(
    "",
    response_model=MessageOut,
    status_code=status.HTTP_201_CREATED,
    summary="Send a direct message to another user",
)
async def send_message(
    data: MessageCreate,
    db: AsyncSession = Depends(get_db),
):
    message = await message_service.send_message(db, data)

    payload = {
        "type": "message:new",
        "message": {
            "id": str(message.id),
            "sender_id": str(message.sender_id),
            "receiver_id": str(message.receiver_id),
            "listing_id": str(message.listing_id) if message.listing_id else None,
            "content": message.content,
            "read_at": message.read_at.isoformat() if message.read_at else None,
            "created_at": message.created_at.isoformat(),
        },
    }
    # Push to both sides so every open tab/device stays in sync in real time.
    await user_manager.send_to_user(str(message.receiver_id), payload)
    await user_manager.send_to_user(str(message.sender_id), payload)

    return message


@router.get(
    "/conversations",
    response_model=List[ConversationOut],
    summary="List a user's conversations (most recent message first)",
)
async def get_conversations(
    user_id: UUID = Query(...),
    db: AsyncSession = Depends(get_db),
):
    return await message_service.list_conversations(db, user_id)


@router.get(
    "/thread",
    response_model=List[MessageOut],
    summary="Get the full message thread between two users",
)
async def get_thread(
    user_id: UUID = Query(...),
    other_user_id: UUID = Query(...),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=200, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
):
    return await message_service.get_thread(db, user_id, other_user_id, skip, limit)


@router.patch(
    "/thread/read",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Mark all messages from other_user_id to user_id as read",
)
async def mark_thread_read(
    user_id: UUID = Query(...),
    other_user_id: UUID = Query(...),
    db: AsyncSession = Depends(get_db),
):
    await message_service.mark_thread_read(db, user_id, other_user_id)


@router.get(
    "/unread-count",
    summary="Get total unread message count for a user (e.g. for a nav badge)",
)
async def get_unread_count(
    user_id: UUID = Query(...),
    db: AsyncSession = Depends(get_db),
):
    count = await message_service.count_unread(db, user_id)
    return {"unread_count": count}
