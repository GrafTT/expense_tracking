from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, SecretStr


class UserCreate(BaseModel):
    """Payload for user registration."""

    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    username: str = Field(min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: SecretStr = Field(min_length=8, max_length=128)


class UserRead(BaseModel):
    """Public user representation."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    username: str
    is_active: bool
    created_at: datetime


class PasswordChange(BaseModel):
    """Payload for changing the current user's password."""

    current_password: SecretStr = Field(min_length=8, max_length=128)
    new_password: SecretStr = Field(min_length=8, max_length=128)
