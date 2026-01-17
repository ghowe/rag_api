from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException, Query, status

from app.services.tryout_store import (
    ConflictError,
    EntityNotFoundError,
    TryoutNotFoundError,
    ValidationError,
    tryout_store,
)
from app.tryout_models import (
    Assessment,
    AssessmentCreate,
    Coach,
    CoachCreate,
    Criterion,
    CriterionCreate,
    Player,
    PlayerCreate,
    Pod,
    PodAssignmentRequest,
    PodCreate,
    RankingResponse,
    Team,
    TeamCreate,
    Tryout,
    TryoutCreate,
)

router = APIRouter(prefix="/tryouts", tags=["tryouts"])


def _raise_http_error(exc: Exception) -> None:
    if isinstance(exc, (TryoutNotFoundError, EntityNotFoundError)):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, ConflictError):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    if isinstance(exc, ValidationError):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    raise exc


@router.post("", response_model=Tryout, status_code=status.HTTP_201_CREATED)
async def create_tryout(payload: TryoutCreate) -> Tryout:
    try:
        return await tryout_store.create_tryout(payload)
    except Exception as exc:
        _raise_http_error(exc)


@router.get("", response_model=list[Tryout])
async def list_tryouts() -> list[Tryout]:
    try:
        return await tryout_store.list_tryouts()
    except Exception as exc:
        _raise_http_error(exc)


@router.post("/{tryout_id}/teams", response_model=Team, status_code=status.HTTP_201_CREATED)
async def create_team(tryout_id: str, payload: TeamCreate) -> Team:
    try:
        return await tryout_store.create_team(tryout_id, payload)
    except Exception as exc:
        _raise_http_error(exc)


@router.get("/{tryout_id}/teams", response_model=list[Team])
async def list_teams(tryout_id: str) -> list[Team]:
    try:
        return await tryout_store.list_teams(tryout_id)
    except Exception as exc:
        _raise_http_error(exc)


@router.post("/{tryout_id}/players", response_model=Player, status_code=status.HTTP_201_CREATED)
async def create_player(tryout_id: str, payload: PlayerCreate) -> Player:
    try:
        return await tryout_store.create_player(tryout_id, payload)
    except Exception as exc:
        _raise_http_error(exc)


@router.get("/{tryout_id}/players", response_model=list[Player])
async def list_players(
    tryout_id: str, team_id: Optional[str] = Query(default=None)
) -> list[Player]:
    try:
        return await tryout_store.list_players(tryout_id, team_id=team_id)
    except Exception as exc:
        _raise_http_error(exc)


@router.post("/{tryout_id}/coaches", response_model=Coach, status_code=status.HTTP_201_CREATED)
async def create_coach(tryout_id: str, payload: CoachCreate) -> Coach:
    try:
        return await tryout_store.create_coach(tryout_id, payload)
    except Exception as exc:
        _raise_http_error(exc)


@router.get("/{tryout_id}/coaches", response_model=list[Coach])
async def list_coaches(tryout_id: str) -> list[Coach]:
    try:
        return await tryout_store.list_coaches(tryout_id)
    except Exception as exc:
        _raise_http_error(exc)


@router.post("/{tryout_id}/criteria", response_model=Criterion, status_code=status.HTTP_201_CREATED)
async def create_criterion(tryout_id: str, payload: CriterionCreate) -> Criterion:
    try:
        return await tryout_store.create_criterion(tryout_id, payload)
    except Exception as exc:
        _raise_http_error(exc)


@router.get("/{tryout_id}/criteria", response_model=list[Criterion])
async def list_criteria(tryout_id: str) -> list[Criterion]:
    try:
        return await tryout_store.list_criteria(tryout_id)
    except Exception as exc:
        _raise_http_error(exc)


@router.post("/{tryout_id}/pods", response_model=Pod, status_code=status.HTTP_201_CREATED)
async def create_pod(tryout_id: str, payload: PodCreate) -> Pod:
    try:
        return await tryout_store.create_pod(tryout_id, payload)
    except Exception as exc:
        _raise_http_error(exc)


@router.get("/{tryout_id}/pods", response_model=list[Pod])
async def list_pods(
    tryout_id: str, week: Optional[int] = Query(default=None, ge=1, le=4)
) -> list[Pod]:
    try:
        return await tryout_store.list_pods(tryout_id, week=week)
    except Exception as exc:
        _raise_http_error(exc)


@router.put(
    "/{tryout_id}/pods/{pod_id}/assignment",
    response_model=Pod,
    status_code=status.HTTP_200_OK,
)
async def assign_pod(
    tryout_id: str, pod_id: str, payload: PodAssignmentRequest
) -> Pod:
    try:
        return await tryout_store.assign_pod(tryout_id, pod_id, payload)
    except Exception as exc:
        _raise_http_error(exc)


@router.post(
    "/{tryout_id}/assessments",
    response_model=Assessment,
    status_code=status.HTTP_201_CREATED,
)
async def create_assessment(
    tryout_id: str, payload: AssessmentCreate
) -> Assessment:
    try:
        return await tryout_store.create_assessment(tryout_id, payload)
    except Exception as exc:
        _raise_http_error(exc)


@router.get("/{tryout_id}/assessments", response_model=list[Assessment])
async def list_assessments(
    tryout_id: str,
    week: Optional[int] = Query(default=None, ge=1, le=4),
    player_id: Optional[str] = Query(default=None),
    pod_id: Optional[str] = Query(default=None),
) -> list[Assessment]:
    try:
        return await tryout_store.list_assessments(
            tryout_id, week=week, player_id=player_id, pod_id=pod_id
        )
    except Exception as exc:
        _raise_http_error(exc)


@router.get("/{tryout_id}/rankings", response_model=RankingResponse)
async def get_rankings(
    tryout_id: str,
    include_incomplete: bool = Query(default=False),
    group_size: Optional[int] = Query(default=None, ge=1),
    tier_count: Optional[int] = Query(default=None, ge=1),
) -> RankingResponse:
    try:
        return await tryout_store.get_rankings(
            tryout_id,
            include_incomplete=include_incomplete,
            group_size=group_size,
            tier_count=tier_count,
        )
    except Exception as exc:
        _raise_http_error(exc)
