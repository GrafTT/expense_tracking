import enum

from sqlalchemy import Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class GroupRole(str, enum.Enum):
    """Member role inside a group."""

    OWNER = "owner"
    MEMBER = "member"


class Group(Base, TimestampMixin):
    """A group of users for shared financial tracking."""

    __tablename__ = "groups"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    owner = relationship("User", back_populates="owned_groups")
    members = relationship(
        "GroupMember",
        back_populates="group",
        cascade="all, delete-orphan",
    )
    transactions = relationship("Transaction", back_populates="group")


class GroupMember(Base, TimestampMixin):
    """Association between a user and a group."""

    __tablename__ = "group_members"
    __table_args__ = (
        UniqueConstraint("group_id", "user_id", name="uq_group_member"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(
        ForeignKey("groups.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    role: Mapped[GroupRole] = mapped_column(
        Enum(GroupRole, name="group_role"),
        default=GroupRole.MEMBER,
        nullable=False,
    )

    group = relationship("Group", back_populates="members")
    user = relationship("User", back_populates="group_memberships")
