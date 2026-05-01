from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..dependencies import get_db
from .. import schemas, services

router = APIRouter(prefix="/summary", tags=["Summary"])


@router.get("", response_model=schemas.DashboardSummary)
def get_dashboard_summary(db: Session = Depends(get_db)) -> schemas.DashboardSummary:
    return services.get_dashboard_summary(db)
