from fastapi import APIRouter, Depends
from app.users.dependencies import get_current_user
from app.stats import service as stats_service
from app.stats.schemas import YearStatsOut

router = APIRouter(prefix="/stats", tags=["stats"])

@router.get("/year/{year}", response_model=YearStatsOut)
def get_year_stats(year: int, user=Depends(get_current_user)):
    return stats_service.get_year_stats(user["id"], year)