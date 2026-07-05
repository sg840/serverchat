from datetime import datetime, timezone
from typing import Dict, List, Optional
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..models.listing import Listing
from ..models.message import Message
from ..models.users import User
from ..schemas.message import ConversationOut, MessageCreate


async def _get_user_or_404(db: AsyncSession, user_id: UUID, label: str) -> User:
    result = await db.execute(
        select(User).where(User.id == user_id, User.deleted_at.is_(None))
    )
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{label} not found",
        )
    return user


async def _get_message_or_404(db: AsyncSession, message_id: UUID) -> Message:
    result = await db.execute(
        select(Message)
        .options(selectinload(Message.sender), selectinload(Message.receiver))
        .where(Message.id == message_id)
    )
    message = result.scalar_one_or_none()
    if message is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found",
        )
    return message


async def send_message(db: AsyncSession, data: MessageCreate) -> Message:
    await _get_user_or_404(db, data.sender_id, "Sender")
    await _get_user_or_404(db, data.receiver_id, "Recipient")

    if data.listing_id is not None:
        result = await db.execute(
            select(Listing).where(Listing.id == data.listing_id)
        )
        if result.scalar_one_or_none() is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Listing not found",
            )

    message = Message(
        sender_id=data.sender_id,
        receiver_id=data.receiver_id,
        listing_id=data.listing_id,
        content=data.content.strip(),
    )
    db.add(message)
    await db.flush()
    await db.commit()
    return await _get_message_or_404(db, message.id)


async def list_conversations(db: AsyncSession, user_id: UUID) -> List[ConversationOut]:
    await _get_user_or_404(db, user_id, "User")

    result = await db.execute(
        select(Message)
        .options(
            selectinload(Message.sender),
            selectinload(Message.receiver),
            selectinload(Message.listing),
        )
        .where(or_(Message.sender_id == user_id, Message.receiver_id == user_id))
        .order_by(Message.created_at.desc())
    )
    messages = list(result.scalars().all())

    latest_by_partner: Dict[UUID, Message] = {}
    unread_by_partner: Dict[UUID, int] = {}

    for message in messages:
        partner_id = (
            message.receiver_id if message.sender_id == user_id else message.sender_id
        )
        if partner_id not in latest_by_partner:
            latest_by_partner[partner_id] = message

        if message.receiver_id == user_id and message.read_at is None:
            unread_by_partner[partner_id] = unread_by_partner.get(partner_id, 0) + 1

    conversations: List[ConversationOut] = []
    for partner_id, last_message in latest_by_partner.items():
        partner = (
            last_message.sender
            if last_message.sender_id == partner_id
            else last_message.receiver
        )
        conversations.append(
            ConversationOut(
                participant=partner,
                listing=last_message.listing,
                last_message=last_message,
                unread_count=unread_by_partner.get(partner_id, 0),
            )
        )

    conversations.sort(key=lambda c: c.last_message.created_at, reverse=True)
    return conversations


async def get_thread(
    db: AsyncSession,
    user_id: UUID,
    other_user_id: UUID,
    skip: int = 0,
    limit: int = 200,
) -> List[Message]:
    await _get_user_or_404(db, user_id, "User")
    await _get_user_or_404(db, other_user_id, "User")

    result = await db.execute(
        select(Message)
        .options(selectinload(Message.sender), selectinload(Message.receiver))
        .where(
            or_(
                and_(Message.sender_id == user_id, Message.receiver_id == other_user_id),
                and_(Message.sender_id == other_user_id, Message.receiver_id == user_id),
            )
        )
        .order_by(Message.created_at.asc())
        .offset(skip)
        .limit(limit)
    )
    return list(result.scalars().all())


async def mark_thread_read(
    db: AsyncSession, user_id: UUID, other_user_id: UUID
) -> int:
    stmt = (
        update(Message)
        .where(
            Message.receiver_id == user_id,
            Message.sender_id == other_user_id,
            Message.read_at.is_(None),
        )
        .values(read_at=datetime.now(timezone.utc))
    )
    result = await db.execute(stmt)
    await db.commit()
    return result.rowcount or 0


async def count_unread(db: AsyncSession, user_id: UUID) -> int:
    result = await db.execute(
        select(func.count(Message.id)).where(
            Message.receiver_id == user_id, Message.read_at.is_(None)
        )
    )
    return result.scalar_one() or 0
