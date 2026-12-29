"""Endpoints for reading and managing school announcements."""

from datetime import date
from typing import Any, Dict, List, Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..database import announcements_collection
from .auth import get_current_teacher

router = APIRouter(prefix="/announcements", tags=["announcements"])


class AnnouncementInput(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    message: str = Field(min_length=1, max_length=2000)
    start_date: Optional[date] = None
    expiration_date: date


def _serialize_announcement(announcement: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": str(announcement["_id"]),
        "title": announcement["title"],
        "message": announcement["message"],
        "start_date": announcement.get("start_date"),
        "expiration_date": announcement["expiration_date"],
    }


def _validate_dates(announcement: AnnouncementInput) -> None:
    if (
        announcement.start_date
        and announcement.start_date > announcement.expiration_date
    ):
        raise HTTPException(
            status_code=422,
            detail="Start date must be on or before the expiration date",
        )


def _announcement_values(announcement: AnnouncementInput) -> Dict[str, Any]:
    _validate_dates(announcement)
    title = announcement.title.strip()
    message = announcement.message.strip()
    if not title or not message:
        raise HTTPException(
            status_code=422,
            detail="Title and message cannot be blank",
        )
    return {
        "title": title,
        "message": message,
        "start_date": (
            announcement.start_date.isoformat()
            if announcement.start_date
            else None
        ),
        "expiration_date": announcement.expiration_date.isoformat(),
    }


@router.get("", response_model=List[Dict[str, Any]])
def get_active_announcements() -> List[Dict[str, Any]]:
    """Get announcements that are currently within their scheduled dates."""
    today = date.today().isoformat()
    announcements = announcements_collection.find({
        "$and": [
            {"expiration_date": {"$gte": today}},
            {"$or": [
                {"start_date": None},
                {"start_date": {"$lte": today}},
            ]},
        ],
    }).sort("expiration_date", 1)
    return [_serialize_announcement(item) for item in announcements]


@router.get("/manage", response_model=List[Dict[str, Any]])
def get_announcements_for_management(
    _current_teacher: Dict[str, Any] = Depends(get_current_teacher),
) -> List[Dict[str, Any]]:
    """List all announcements for an authenticated teacher."""
    announcements = announcements_collection.find().sort(
        "expiration_date", 1
    )
    return [_serialize_announcement(item) for item in announcements]


@router.post("", response_model=Dict[str, str], status_code=201)
def create_announcement(
    announcement: AnnouncementInput,
    _current_teacher: Dict[str, Any] = Depends(get_current_teacher),
) -> Dict[str, str]:
    """Create an announcement for an authenticated teacher."""
    result = announcements_collection.insert_one(
        _announcement_values(announcement)
    )
    return {"id": str(result.inserted_id)}


@router.put("/{announcement_id}", response_model=Dict[str, str])
def update_announcement(
    announcement_id: str,
    announcement: AnnouncementInput,
    _current_teacher: Dict[str, Any] = Depends(get_current_teacher),
) -> Dict[str, str]:
    """Update an announcement for an authenticated teacher."""
    if not ObjectId.is_valid(announcement_id):
        raise HTTPException(status_code=404, detail="Announcement not found")
    result = announcements_collection.update_one(
        {"_id": ObjectId(announcement_id)},
        {"$set": _announcement_values(announcement)},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Announcement not found")
    return {"id": announcement_id}


@router.delete("/{announcement_id}", response_model=Dict[str, str])
def delete_announcement(
    announcement_id: str,
    _current_teacher: Dict[str, Any] = Depends(get_current_teacher),
) -> Dict[str, str]:
    """Delete an announcement for an authenticated teacher."""
    if not ObjectId.is_valid(announcement_id):
        raise HTTPException(status_code=404, detail="Announcement not found")
    result = announcements_collection.delete_one(
        {"_id": ObjectId(announcement_id)}
    )
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Announcement not found")
    return {"id": announcement_id}
