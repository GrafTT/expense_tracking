from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Group, GroupMember, GroupRole, User
from app.schemas.group import GroupCreate, GroupUpdate, MemberAdd


class GroupService:
    """Business logic for groups and memberships."""

    @staticmethod
    async def get_membership(
        db: AsyncSession,
        group_id: int,
        user_id: int,
    ) -> GroupMember | None:
        """Return a membership record if it exists."""
        result = await db.execute(
            select(GroupMember).where(
                GroupMember.group_id == group_id,
                GroupMember.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_for_member(db: AsyncSession, group_id: int, user: User) -> Group:
        """Return a group if the user is a member, otherwise 404."""
        result = await db.execute(
            select(Group).options(selectinload(Group.members)).where(Group.id == group_id)
        )
        group = result.scalar_one_or_none()

        membership = await GroupService.get_membership(db, group_id, user.id)
        if group is None or membership is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Group not found",
            )

        return group

    @staticmethod
    async def get_for_owner(db: AsyncSession, group_id: int, user: User) -> Group:
        """Return a group only if the user is its owner."""
        group = await GroupService.get_for_member(db, group_id, user)

        if group.owner_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the group owner can perform this action",
            )

        return group

    @staticmethod
    async def create(db: AsyncSession, user: User, payload: GroupCreate) -> Group:
        """Create a group and make the creator its owner."""
        group = Group(name=payload.name.strip(), owner_id=user.id)
        group.members.append(GroupMember(user_id=user.id, role=GroupRole.OWNER))

        db.add(group)
        await db.commit()
        await db.refresh(group)
        # Reload with members to avoid lazy loading issues
        await db.refresh(group, attribute_names=["members"])
        return group

    @staticmethod
    async def list_for_user(db: AsyncSession, user: User) -> list[Group]:
        """Return all groups where the user is a member."""
        result = await db.scalars(
            select(Group)
            .options(selectinload(Group.members))
            .join(GroupMember, GroupMember.group_id == Group.id)
            .where(GroupMember.user_id == user.id)
            .order_by(Group.name)
        )
        return list(result.all())

    @staticmethod
    async def rename(db: AsyncSession, group: Group, payload: GroupUpdate) -> Group:
        """Rename a group."""
        group.name = payload.name.strip()
        await db.commit()
        await db.refresh(group)
        return group

    @staticmethod
    async def delete(db: AsyncSession, group: Group) -> None:
        """Delete a group; its transactions stay with their authors."""
        await db.delete(group)
        await db.commit()

    @staticmethod
    async def add_member(db: AsyncSession, group: Group, payload: MemberAdd) -> Group:
        """Add a user to a group by username."""
        result = await db.execute(select(User).where(User.username == payload.username.lower()))
        target = result.scalar_one_or_none()

        if target is None or not target.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        membership = await GroupService.get_membership(db, group.id, target.id)
        if membership is not None:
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
        await db.commit()
        await db.refresh(group)
        return group

    @staticmethod
    async def remove_member(
        db: AsyncSession,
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

        membership = await GroupService.get_membership(db, group.id, user_id)

        if membership is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Member not found",
            )

        await db.delete(membership)
        await db.commit()
