import asyncio
from app.router import websocket

# from app.scheduler import auction_scheduler
from app.core.logger import logger
from contextlib import asynccontextmanager
from app.core.exceptions import register_exception_handlers
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi import HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .router import auctions, bids, categories, comments, listings, messages, reviews, users
from .router.websockets import router as ws_router

app = FastAPI(title="Flipit API")

# -------------------------
# CORS
# ==========================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Replace with frontend URL in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------
# ROUTERS
# -------------------------
app.include_router(users.router)
app.include_router(listings.router)
app.include_router(categories.router)
app.include_router(bids.router)
app.include_router(auctions.router)
app.include_router(comments.router)
app.include_router(reviews.router)
app.include_router(messages.router)
app.include_router(ws_router)


# ==========================================================
# HEALTH CHECK
# -------------------------
@app.get("/health", tags=["Health"])
def health():
    return {"message": "Flipit API running"}
