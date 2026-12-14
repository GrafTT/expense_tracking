from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Query, Response

from app.core.dependencies import AsyncDbSession, CurrentUser
from app.models import TransactionType
from app.services.export_service import ExportService

router = APIRouter(prefix="/export", tags=["Export"])

MEDIA_TYPES = {
    "csv": "text/csv; charset=utf-8",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


@router.get("/transactions")
async def export_transactions(
    user: CurrentUser,
    db: AsyncDbSession,
    format: Annotated[Literal["csv", "xlsx"], Query()] = "csv",
    type: Annotated[TransactionType | None, Query()] = None,
    category_id: Annotated[int | None, Query()] = None,
    group_id: Annotated[int | None, Query()] = None,
    date_from: Annotated[date | None, Query()] = None,
    date_to: Annotated[date | None, Query()] = None,
) -> Response:
    """Download accessible transactions as a CSV or XLSX file."""
    rows = await ExportService.fetch_rows(db, user, type, category_id, group_id, date_from, date_to)
    if format == "csv":
        content = ExportService.to_csv(rows)
    else:
        content = ExportService.to_xlsx(rows)

    filename = f"transactions_{date.today()}.{format}"
    return Response(
        content=content,
        media_type=MEDIA_TYPES[format],
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
