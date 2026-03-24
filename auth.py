"""
routes/auth.py – /api/auth endpoints: register, login, me
"""
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, status, Depends
import uuid

from database import users_col
from models.schemas import UserCreate, UserLogin, UserOut, Token
from utils.auth_utils import (
    hash_password, verify_password,
    create_access_token, get_current_user,
)

router = APIRouter(prefix="/api/auth", tags=["Auth"])


# ── Register ──────────────────────────────────────────────────────────────────

@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(payload: UserCreate):
    col = users_col()

    # Uniqueness check
    if await col.find_one({"email": payload.email}):
        raise HTTPException(400, "Email already registered.")
    if await col.find_one({"username": payload.username}):
        raise HTTPException(400, "Username already taken.")

    user_id = str(uuid.uuid4())
    now     = datetime.now(timezone.utc)

    doc = {
        "user_id":    user_id,
        "username":   payload.username,
        "email":      payload.email,
        "hashed_pw":  hash_password(payload.password),
        "created_at": now,
    }
    await col.insert_one(doc)

    user_out = UserOut(
        user_id=user_id,
        username=payload.username,
        email=payload.email,
        created_at=now,
    )
    token = create_access_token({
        "sub":      user_id,
        "email":    payload.email,
        "username": payload.username,
    })
    return Token(access_token=token, user=user_out)


# ── Login ─────────────────────────────────────────────────────────────────────

@router.post("/login", response_model=Token)
async def login(payload: UserLogin):
    col  = users_col()
    user = await col.find_one({"email": payload.email})

    if not user or not verify_password(payload.password, user["hashed_pw"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    user_out = UserOut(
        user_id=user["user_id"],
        username=user["username"],
        email=user["email"],
        created_at=user["created_at"],
    )
    token = create_access_token({
        "sub":      user["user_id"],
        "email":    user["email"],
        "username": user["username"],
    })
    return Token(access_token=token, user=user_out)


# ── Current user ──────────────────────────────────────────────────────────────

@router.get("/me", response_model=UserOut)
async def me(current: dict = Depends(get_current_user)):
    col  = users_col()
    user = await col.find_one({"user_id": current["user_id"]})
    if not user:
        raise HTTPException(404, "User not found.")
    return UserOut(
        user_id=user["user_id"],
        username=user["username"],
        email=user["email"],
        created_at=user["created_at"],
    )
