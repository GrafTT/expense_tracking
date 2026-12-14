import csv
import io
from datetime import date
from typing import Any

from fastapi import HTTPException, status
from openpyxl import Workbook
from openpyxl.styles import Font
from sqlalchemy import Row, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Category, GroupMember, Transaction, TransactionType, User
from app.services.group_service import GroupService

MAX_EXPORT_ROWS = 50_000
HEADERS = ["ID", "Date", "Type", "Category", "Title", "Description", "Amount", "Group ID"]
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize(value: str) -> str:
    """Neutralize spreadsheet formula injection in user-provided text."""
    return f"'{value}" if value.startswith(FORMULA_PREFIXES) else value


class ExportService:
    """Builds CSV and XLSX exports of accessible transactions."""

    @staticmethod
    async def fetch_rows(
        db: AsyncSession,
        user: User,
        transaction_type: TransactionType | None,
        category_id: int | None,
        group_id: int | None,
        date_from: date | None,
        date_to: date | None,
    ) -> list[Row[Any]]:
        """Return accessible transactions matching the filters."""
        if date_from and date_to and date_from > date_to:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="date_from must not be later than date_to",
            )

        if group_id is not None:
            await GroupService.get_for_member(db, group_id, user)

        member_groups = select(GroupMember.group_id).where(GroupMember.user_id == user.id)

        statement = (
            select(
                Transaction.id,
                Transaction.transaction_date,
                Transaction.type,
                Category.name,
                Transaction.title,
                Transaction.description,
                Transaction.amount,
                Transaction.group_id,
            )
            .select_from(Transaction)
            .join(Category, Category.id == Transaction.category_id)
            .where((Transaction.user_id == user.id) | (Transaction.group_id.in_(member_groups)))
        )

        if transaction_type is not None:
            statement = statement.where(Transaction.type == transaction_type)
        if category_id is not None:
            statement = statement.where(Transaction.category_id == category_id)
        if group_id is not None:
            statement = statement.where(Transaction.group_id == group_id)
        if date_from is not None:
            statement = statement.where(Transaction.transaction_date >= date_from)
        if date_to is not None:
            statement = statement.where(Transaction.transaction_date <= date_to)

        statement = statement.order_by(
            Transaction.transaction_date.desc(), Transaction.id.desc()
        ).limit(MAX_EXPORT_ROWS + 1)

        result = await db.execute(statement)
        rows = list(result.all())

        if len(rows) > MAX_EXPORT_ROWS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Too many rows (limit {MAX_EXPORT_ROWS}); narrow the filters",
            )

        return rows

    @staticmethod
    def to_csv(rows: list[Row[Any]]) -> bytes:
        """Render rows as UTF-8 CSV with BOM so Excel detects the encoding."""
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(HEADERS)

        for row in rows:
            writer.writerow(
                [
                    row.id,
                    row.transaction_date.isoformat(),
                    row.type.value,
                    sanitize(row.name),
                    sanitize(row.title),
                    sanitize(row.description or ""),
                    f"{row.amount:.2f}",
                    row.group_id or "",
                ]
            )

        return buffer.getvalue().encode("utf-8-sig")

    @staticmethod
    def to_xlsx(rows: list[Row[Any]]) -> bytes:
        """Render rows as an in-memory XLSX workbook."""
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Transactions"
        sheet.append(HEADERS)

        for cell in sheet[1]:
            cell.font = Font(bold=True)

        for row in rows:
            sheet.append(
                [
                    row.id,
                    row.transaction_date,
                    row.type.value,
                    sanitize(row.name),
                    sanitize(row.title),
                    sanitize(row.description or ""),
                    row.amount,
                    row.group_id,
                ]
            )

        for line in sheet.iter_rows(min_row=2):
            line[1].number_format = "YYYY-MM-DD"
            line[6].number_format = "#,##0.00"

        for letter, width in zip("ABCDEFGH", (8, 12, 10, 20, 30, 40, 14, 10), strict=False):
            sheet.column_dimensions[letter].width = width

        sheet.freeze_panes = "A2"

        buffer = io.BytesIO()
        workbook.save(buffer)
        return buffer.getvalue()
