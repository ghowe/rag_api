from __future__ import annotations

from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class TryoutCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    start_date: Optional[date] = None


class Tryout(BaseModel):
    id: str
    name: str
    start_date: Optional[date] = None
    weeks: int = 4
    created_at: datetime


class TeamCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class Team(BaseModel):
    id: str
    name: str


class PlayerCreate(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    team_id: str


class Player(BaseModel):
    id: str
    first_name: str
    last_name: str
    team_id: str


class CoachCreate(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: Optional[str] = Field(default=None, max_length=255)


class Coach(BaseModel):
    id: str
    first_name: str
    last_name: str
    email: Optional[str] = None


class CriterionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: Optional[str] = Field(default=None, max_length=500)
    max_score: int = Field(gt=0, le=100)
    weight: float = Field(gt=0)


class Criterion(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    max_score: int
    weight: float


class PodCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    week: int = Field(ge=1, le=4)


class PodAssignmentRequest(BaseModel):
    player_ids: List[str] = Field(min_length=1)
    coach_id: str

    @field_validator("player_ids")
    @classmethod
    def validate_unique_players(cls, value: List[str]) -> List[str]:
        if len(set(value)) != len(value):
            raise ValueError("player_ids must be unique")
        return value


class Pod(BaseModel):
    id: str
    name: str
    week: int
    player_ids: List[str] = Field(default_factory=list)
    coach_id: Optional[str] = None


class AssessmentScore(BaseModel):
    criterion_id: str
    score: float = Field(ge=0)


class AssessmentCreate(BaseModel):
    player_id: str
    pod_id: str
    coach_id: str
    week: int = Field(ge=1, le=4)
    scores: List[AssessmentScore] = Field(min_length=1)
    notes: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("scores")
    @classmethod
    def validate_unique_scores(cls, value: List[AssessmentScore]) -> List[AssessmentScore]:
        criterion_ids = [score.criterion_id for score in value]
        if len(set(criterion_ids)) != len(criterion_ids):
            raise ValueError("scores must be unique per criterion_id")
        return value


class Assessment(BaseModel):
    id: str
    player_id: str
    pod_id: str
    coach_id: str
    week: int
    scores: List[AssessmentScore]
    notes: Optional[str] = None
    total_score: float
    normalized_score: float
    created_at: datetime


class CriterionAverage(BaseModel):
    criterion_id: str
    name: str
    average_score: float
    max_score: int
    weight: float


class PlayerRanking(BaseModel):
    player_id: str
    player_name: str
    team_id: str
    overall_score: float
    assessments_completed: int
    weeks_completed: int
    is_complete: bool
    criteria_averages: List[CriterionAverage]
    rank: int


class RankingGroup(BaseModel):
    label: str
    player_ids: List[str]


class RankingResponse(BaseModel):
    tryout_id: str
    rankings: List[PlayerRanking]
    groups: Optional[List[RankingGroup]] = None
