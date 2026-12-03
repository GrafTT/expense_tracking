from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Group, GroupMember, GroupRole, User
from app.schemas.group import GroupCreate, GroupUpdate, MemberAdd


class GroupService:
    """Business logic for groups and memberships."""

    @staticmethod
    def get_membership(
        db: Session,
        group_id: int,
        user_id: int,
    ) -> GroupMember | None:
        """Return a membership record if it exists."""
        return db.scalar(
            select(GroupMember).where(
                GroupMember.group_id == group_id,
                GroupMember.user_id == user_id,
            )
        )

    @staticmethod
    def get_for_member(db: Session, group_id: int, user: User) -> Group:
        """Return a group if the user is a member, otherwise 404."""
        group = db.scalar(
            select(Group)
            .options(selectinload(Group.members))
            .where(Group.id == group_id)
        )

        if group is None or GroupService.get_membership(db, group_id, user.id) is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Group not found",
            )

        return group

    @staticmethod
    def get_for_owner(db: Session, group_id: int, user: User) -> Group:
        """Return a group only if the user is its owner."""
        group = GroupService.get_for_member(db, group_id, user)

        if group.owner_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the group owner can perform this action",
            )

        return group

    @staticmethod
    def create(db: Session, user: User, payload: GroupCreate) -> Group:
        """Create a group and make the creator its owner."""
        group = Group(name=payload.name.strip(), owner_id=user.id)
        group.members.append(GroupMember(user_id=user.id, role=GroupRole.OWNER))

        db.add(group)
        db.commit()
        db.refresh(group)
        return group

    @staticmethod
    def list_for_user(db: Session, user: User) -> list[Group]:
        """Return all groups where the user is a member."""
        return list(
            db.scalars(
                select(Group)
                .options(selectinload(Group.members))
                .join(GroupMember, GroupMember.group_id == Group.id)
                .where(GroupMember.user_id == user.id)
                .order_by(Group.name)
            )
        )

    @staticmethod
    def rename(db: Session, group: Group, payload: GroupUpdate) -> Group:
        """Rename a group."""
        group.name = payload.name.strip()
        db.commit()
        db.refresh(group)
        return group

    @staticmethod
    def delete(db: Session, group: Group) -> None:
        """Delete a group; its transactions stay with their authors."""
        db.delete(group)
        db.commit()

    @staticmethod
    def add_member(db: Session, group: Group, payload: MemberAdd) -> Group:
        """Add a user to a group by username."""
        target = db.scalar(
            select(User).where(User.username == payload.username.lower())
        )

        if target is None or not target.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        if GroupService.get_membership(db, group.id, target.id) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="User is already a member",
            )

        db.add(
            GroupMember(
                group_id=group.id,
                user_id=target.id,
                role=GroupRole.MEMBER,
            )
        )
        db.commit()
        db.refresh(group)
        return group

    @staticmethod
    def remove_member(
        db: Session,
        group: Group,
        actor: User,
        user_id: int,
    ) -> None:
        """Remove a member; owners remove anyone, members only themselves."""
        if actor.id != group.owner_id and actor.id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can remove only yourself",
            )

        if user_id == group.owner_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Owner cannot leave the group; delete it instead",
            )

        membership = GroupService.get_membership(db, group.id, user_id)

        if membership is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Member not found",
            )

        db.delete(membership)
        db.commit()
