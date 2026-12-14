from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.category import TransactionType


class CategoryBase(BaseModel):
    """Base category fields."""

    name: str = Field(min_length=1, max_length=100)
    type: TransactionType


class CategoryCreate(CategoryBase):
    """Payload for creating a category."""


class CategoryUpdate(BaseModel):
    """Payload for updating a category."""

    name: str | None = Field(default=None, min_length=1, max_length=100)
    type: TransactionType | None = None


class CategoryRead(CategoryBase):
    """Category representation returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    is_system: bool
    created_at: datetime
    updated_at: datetime
