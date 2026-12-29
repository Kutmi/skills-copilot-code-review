"""
Authentication endpoints for the High School Management System API
"""

from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from typing import Dict, Any, Optional

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response
from pydantic import BaseModel

from ..database import (
    auth_sessions_collection,
    teachers_collection,
    verify_password,
)

router = APIRouter(
    prefix="/auth",
    tags=["auth"]
)

SESSION_COOKIE = "session_token"
SESSION_DURATION = timedelta(days=7)


class LoginRequest(BaseModel):
    username: str
    password: str


def _session_token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def get_current_teacher(
    session_token: Optional[str] = Cookie(None, alias=SESSION_COOKIE),
) -> Dict[str, Any]:
    """Return the teacher associated with a valid server-side session."""
    if not session_token:
        raise HTTPException(status_code=401, detail="Authentication required")

    session = auth_sessions_collection.find_one({
        "_id": _session_token_hash(session_token),
        "expires_at": {"$gt": datetime.now(timezone.utc)},
    })
    if not session:
        raise HTTPException(status_code=401, detail="Authentication required")

    teacher = teachers_collection.find_one({"_id": session["username"]})
    if not teacher:
        raise HTTPException(status_code=401, detail="Authentication required")

    return {
        "username": teacher["username"],
        "display_name": teacher["display_name"],
        "role": teacher["role"],
    }


@router.post("/login")
def login(
    credentials: LoginRequest,
    request: Request,
    response: Response,
) -> Dict[str, Any]:
    """Login a teacher account"""
    # Find the teacher in the database
    teacher = teachers_collection.find_one({"_id": credentials.username})

    # Verify password using Argon2 verifier from database.py
    if not teacher or not verify_password(
        teacher.get("password", ""), credentials.password
    ):
        raise HTTPException(
            status_code=401, detail="Invalid username or password")

    token = secrets.token_urlsafe(32)
    auth_sessions_collection.insert_one({
        "_id": _session_token_hash(token),
        "username": teacher["username"],
        "expires_at": datetime.now(timezone.utc) + SESSION_DURATION,
    })
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="lax",
        max_age=int(SESSION_DURATION.total_seconds()),
        path="/",
    )

    return {
        "username": teacher["username"],
        "display_name": teacher["display_name"],
        "role": teacher["role"]
    }


@router.get("/check-session")
def check_session(
    current_teacher: Dict[str, Any] = Depends(get_current_teacher),
) -> Dict[str, Any]:
    """Return the authenticated teacher for the current browser session."""
    return current_teacher


@router.post("/logout")
def logout(
    response: Response,
    session_token: Optional[str] = Cookie(None, alias=SESSION_COOKIE),
) -> Dict[str, str]:
    """Revoke the current session and clear its browser cookie."""
    if session_token:
        auth_sessions_collection.delete_one({
            "_id": _session_token_hash(session_token)
        })
    response.delete_cookie(key=SESSION_COOKIE, path="/", samesite="lax")
    return {"message": "Logged out"}
