from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_workspace_id
from app.core.database import get_db
from app.schemas import (
    AnalyticsSummary,
    SubmissionItem,
    SubmissionListResponse,
)
from app.services.submission import SubmissionService

router = APIRouter(prefix="/api/v1", tags=["dashboard"])


def _validate_date_range(date_from: datetime | None, date_to: datetime | None) -> None:
    if date_from is not None and date_to is not None and date_from > date_to:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="date_from must not be after date_to",
        )


@router.get(
    "/widgets/{widget_id}/submissions",
    response_model=SubmissionListResponse,
)
async def list_widget_submissions(
    widget_id: UUID,
    workspace_id: UUID = Depends(get_current_workspace_id),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    date_from: datetime | None = Query(None),
    date_to: datetime | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """List submissions for a widget, scoped to the authenticated workspace."""
    _validate_date_range(date_from, date_to)
    service = SubmissionService(db)
    submissions = await service.list_submissions(
        workspace_id=workspace_id,
        limit=limit,
        offset=offset,
        widget_id=widget_id,
        date_from=date_from,
        date_to=date_to,
    )
    total = await service.submission_repo.count_for_workspace(
        workspace_id, widget_id, date_from, date_to
    )
    return SubmissionListResponse(
        items=[
            SubmissionItem.model_validate(s) for s in submissions
        ],
        total=total,
        next_cursor=None,
    )


@router.get(
    "/submissions",
    response_model=SubmissionListResponse,
)
async def list_workspace_submissions(
    workspace_id: UUID = Depends(get_current_workspace_id),
    widget_id: UUID | None = Query(None),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    date_from: datetime | None = Query(None),
    date_to: datetime | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """List submissions for the authenticated workspace."""
    _validate_date_range(date_from, date_to)
    service = SubmissionService(db)
    submissions = await service.list_submissions(
        workspace_id=workspace_id,
        limit=limit,
        offset=offset,
        widget_id=widget_id,
        date_from=date_from,
        date_to=date_to,
    )
    total = await service.submission_repo.count_for_workspace(
        workspace_id, widget_id, date_from, date_to
    )
    return SubmissionListResponse(
        items=[
            SubmissionItem.model_validate(s) for s in submissions
        ],
        total=total,
        next_cursor=None,
    )


@router.get(
    "/analytics/summary",
    response_model=AnalyticsSummary,
)
async def get_analytics_summary(
    workspace_id: UUID = Depends(get_current_workspace_id),
    widget_id: UUID | None = Query(None),
    date_from: datetime | None = Query(None),
    date_to: datetime | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """Return basic analytics aggregates for the authenticated workspace.

    All data is scoped to the authenticated workspace. Analytics never
    aggregate across tenants.
    """
    _validate_date_range(date_from, date_to)
    service = SubmissionService(db)
    summary = await service.get_analytics_summary(
        workspace_id=workspace_id,
        date_from=date_from,
        date_to=date_to,
        widget_id=widget_id,
    )
    return AnalyticsSummary(**summary)
