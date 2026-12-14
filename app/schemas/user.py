from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator


def validate_password_strength(value: str) -> str:
    """Require at least one letter and one digit in a password."""
    if not any(ch.isalpha() for ch in value) or not any(ch.isdigit() for ch in value):
        raise ValueError("Password must contain at least one letter and one digit")
    return value


class UserCreate(BaseModel):
    """Payload for user registration."""

    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    username: str = Field(min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: SecretStr = Field(min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def _check_password(cls, value: SecretStr) -> SecretStr:
        """Apply password strength rules."""
        validate_password_strength(value.get_secret_value())
        return value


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

    @field_validator("new_password")
    @classmethod
    def _check_new_password(cls, value: SecretStr) -> SecretStr:
        """Apply password strength rules to the new password."""
        validate_password_strength(value.get_secret_value())
        return value
