from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.group import GroupRole


class GroupCreate(BaseModel):
    """Payload for creating a group."""

    name: str = Field(min_length=1, max_length=150)


class GroupUpdate(BaseModel):
    """Payload for renaming a group."""

    name: str = Field(min_length=1, max_length=150)


class MemberAdd(BaseModel):
    """Payload for adding a member by username."""

    username: str = Field(min_length=3, max_length=50)


class MemberRead(BaseModel):
    """Group member representation."""

    model_config = ConfigDict(from_attributes=True)

    user_id: int
    role: GroupRole
    created_at: datetime


class GroupRead(BaseModel):
    """Group representation with its members."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    owner_id: int
    created_at: datetime
    updated_at: datetime
    members: list[MemberRead] = []
