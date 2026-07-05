from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.websockets.manager import manager, user_manager

router = APIRouter()


@router.websocket("/ws/listings/{listing_id}")
async def websocket_endpoint(websocket: WebSocket, listing_id: str):
    await manager.connect(listing_id, websocket)

    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(listing_id, websocket)


@router.websocket("/ws/messages/{user_id}")
async def messages_websocket_endpoint(websocket: WebSocket, user_id: str):
    """
    Live channel for a single user's inbox. The server pushes a JSON payload
    here whenever a new message is created for/by this user (see
    services/message.py -> send_message). The client doesn't need to send
    anything over this socket; it's push-only.
    """
    await user_manager.connect(user_id, websocket)

    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        user_manager.disconnect(user_id, websocket)