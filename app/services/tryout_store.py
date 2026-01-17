from __future__ import annotations

import asyncio
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional
from uuid import uuid4

from app.tryout_models import (
    Assessment,
    AssessmentCreate,
    Coach,
    CoachCreate,
    Criterion,
    CriterionAverage,
    CriterionCreate,
    Player,
    PlayerCreate,
    PlayerRanking,
    Pod,
    PodAssignmentRequest,
    PodCreate,
    RankingGroup,
    RankingResponse,
    Team,
    TeamCreate,
    Tryout,
    TryoutCreate,
)


class TryoutNotFoundError(Exception):
    pass


class EntityNotFoundError(Exception):
    pass


class ConflictError(Exception):
    pass


class ValidationError(Exception):
    pass


@dataclass
class TryoutState:
    tryout: Tryout
    teams: Dict[str, Team] = field(default_factory=dict)
    players: Dict[str, Player] = field(default_factory=dict)
    coaches: Dict[str, Coach] = field(default_factory=dict)
    criteria: Dict[str, Criterion] = field(default_factory=dict)
    pods: Dict[str, Pod] = field(default_factory=dict)
    assessments: Dict[str, Assessment] = field(default_factory=dict)


def _new_id() -> str:
    return uuid4().hex


def _utc_now() -> datetime:
    return datetime.now(tz=timezone.utc)


class TryoutStore:
    def __init__(self) -> None:
        self._tryouts: Dict[str, TryoutState] = {}
        self._lock = asyncio.Lock()

    def _get_state(self, tryout_id: str) -> TryoutState:
        state = self._tryouts.get(tryout_id)
        if not state:
            raise TryoutNotFoundError(f"Tryout '{tryout_id}' was not found.")
        return state

    async def create_tryout(self, payload: TryoutCreate) -> Tryout:
        async with self._lock:
            tryout_id = _new_id()
            tryout = Tryout(
                id=tryout_id,
                name=payload.name,
                start_date=payload.start_date,
                weeks=4,
                created_at=_utc_now(),
            )
            self._tryouts[tryout_id] = TryoutState(tryout=tryout)
            return tryout

    async def list_tryouts(self) -> List[Tryout]:
        async with self._lock:
            return [state.tryout for state in self._tryouts.values()]

    async def create_team(self, tryout_id: str, payload: TeamCreate) -> Team:
        async with self._lock:
            state = self._get_state(tryout_id)
            team = Team(id=_new_id(), name=payload.name)
            state.teams[team.id] = team
            return team

    async def list_teams(self, tryout_id: str) -> List[Team]:
        async with self._lock:
            state = self._get_state(tryout_id)
            return list(state.teams.values())

    async def create_player(self, tryout_id: str, payload: PlayerCreate) -> Player:
        async with self._lock:
            state = self._get_state(tryout_id)
            if payload.team_id not in state.teams:
                raise EntityNotFoundError(
                    f"Team '{payload.team_id}' was not found for this tryout."
                )
            player = Player(
                id=_new_id(),
                first_name=payload.first_name,
                last_name=payload.last_name,
                team_id=payload.team_id,
            )
            state.players[player.id] = player
            return player

    async def list_players(
        self, tryout_id: str, team_id: Optional[str] = None
    ) -> List[Player]:
        async with self._lock:
            state = self._get_state(tryout_id)
            if team_id and team_id not in state.teams:
                raise EntityNotFoundError(
                    f"Team '{team_id}' was not found for this tryout."
                )
            players = list(state.players.values())
            if team_id:
                players = [player for player in players if player.team_id == team_id]
            return players

    async def create_coach(self, tryout_id: str, payload: CoachCreate) -> Coach:
        async with self._lock:
            state = self._get_state(tryout_id)
            coach = Coach(
                id=_new_id(),
                first_name=payload.first_name,
                last_name=payload.last_name,
                email=payload.email,
            )
            state.coaches[coach.id] = coach
            return coach

    async def list_coaches(self, tryout_id: str) -> List[Coach]:
        async with self._lock:
            state = self._get_state(tryout_id)
            return list(state.coaches.values())

    async def create_criterion(self, tryout_id: str, payload: CriterionCreate) -> Criterion:
        async with self._lock:
            state = self._get_state(tryout_id)
            criterion = Criterion(
                id=_new_id(),
                name=payload.name,
                description=payload.description,
                max_score=payload.max_score,
                weight=payload.weight,
            )
            state.criteria[criterion.id] = criterion
            return criterion

    async def list_criteria(self, tryout_id: str) -> List[Criterion]:
        async with self._lock:
            state = self._get_state(tryout_id)
            return list(state.criteria.values())

    async def create_pod(self, tryout_id: str, payload: PodCreate) -> Pod:
        async with self._lock:
            state = self._get_state(tryout_id)
            if payload.week > state.tryout.weeks:
                raise ValidationError(
                    f"Week must be between 1 and {state.tryout.weeks}."
                )
            pod = Pod(id=_new_id(), name=payload.name, week=payload.week)
            state.pods[pod.id] = pod
            return pod

    async def list_pods(self, tryout_id: str, week: Optional[int] = None) -> List[Pod]:
        async with self._lock:
            state = self._get_state(tryout_id)
            pods = list(state.pods.values())
            if week is not None:
                pods = [pod for pod in pods if pod.week == week]
            return pods

    async def assign_pod(
        self, tryout_id: str, pod_id: str, payload: PodAssignmentRequest
    ) -> Pod:
        async with self._lock:
            state = self._get_state(tryout_id)
            pod = state.pods.get(pod_id)
            if not pod:
                raise EntityNotFoundError(f"Pod '{pod_id}' was not found.")

            missing_players = [
                player_id
                for player_id in payload.player_ids
                if player_id not in state.players
            ]
            if missing_players:
                raise EntityNotFoundError(
                    f"Players not found: {', '.join(missing_players)}"
                )

            if payload.coach_id not in state.coaches:
                raise EntityNotFoundError(
                    f"Coach '{payload.coach_id}' was not found for this tryout."
                )

            other_pods = [
                other_pod
                for other_pod in state.pods.values()
                if other_pod.week == pod.week and other_pod.id != pod_id
            ]
            assigned_players = {
                player_id
                for other_pod in other_pods
                for player_id in other_pod.player_ids
            }
            conflicting_players = assigned_players.intersection(payload.player_ids)
            if conflicting_players:
                raise ConflictError(
                    "Players already assigned to another pod this week: "
                    + ", ".join(sorted(conflicting_players))
                )

            for other_pod in other_pods:
                if other_pod.coach_id == payload.coach_id:
                    raise ConflictError(
                        f"Coach '{payload.coach_id}' is already assigned to another pod in week {pod.week}."
                    )

            pod.player_ids = list(payload.player_ids)
            pod.coach_id = payload.coach_id
            state.pods[pod.id] = pod
            return pod

    async def create_assessment(
        self, tryout_id: str, payload: AssessmentCreate
    ) -> Assessment:
        async with self._lock:
            state = self._get_state(tryout_id)

            pod = state.pods.get(payload.pod_id)
            if not pod:
                raise EntityNotFoundError(f"Pod '{payload.pod_id}' was not found.")

            if payload.week != pod.week:
                raise ValidationError("Assessment week must match the pod week.")

            if payload.player_id not in state.players:
                raise EntityNotFoundError(
                    f"Player '{payload.player_id}' was not found for this tryout."
                )

            if payload.coach_id not in state.coaches:
                raise EntityNotFoundError(
                    f"Coach '{payload.coach_id}' was not found for this tryout."
                )

            if not pod.coach_id:
                raise ValidationError(
                    "Pod must have an assigned coach before assessments can be submitted."
                )

            if pod.coach_id != payload.coach_id:
                raise ValidationError("Coach is not assigned to this pod.")

            if payload.player_id not in pod.player_ids:
                raise ValidationError("Player is not assigned to this pod.")

            if not state.criteria:
                raise ValidationError(
                    "Assessment criteria must be defined before submitting assessments."
                )

            criteria_ids = set(state.criteria.keys())
            submitted_ids = {score.criterion_id for score in payload.scores}
            missing_ids = criteria_ids - submitted_ids
            extra_ids = submitted_ids - criteria_ids
            if missing_ids:
                raise ValidationError(
                    "Missing scores for criteria: " + ", ".join(sorted(missing_ids))
                )
            if extra_ids:
                raise ValidationError(
                    "Unknown criteria provided: " + ", ".join(sorted(extra_ids))
                )

            for assessment in state.assessments.values():
                if (
                    assessment.player_id == payload.player_id
                    and assessment.week == payload.week
                ):
                    raise ConflictError(
                        "Assessment already submitted for this player and week."
                    )

            total_weight = sum(
                criterion.weight for criterion in state.criteria.values()
            )
            if total_weight <= 0:
                raise ValidationError("Total criteria weight must be greater than zero.")

            weighted_sum = 0.0
            for score in payload.scores:
                criterion = state.criteria[score.criterion_id]
                if score.score > criterion.max_score:
                    raise ValidationError(
                        f"Score {score.score} exceeds max_score {criterion.max_score} for '{criterion.name}'."
                    )
                weighted_sum += (score.score / criterion.max_score) * criterion.weight

            normalized_score = round((weighted_sum / total_weight) * 100, 2)
            assessment = Assessment(
                id=_new_id(),
                player_id=payload.player_id,
                pod_id=payload.pod_id,
                coach_id=payload.coach_id,
                week=payload.week,
                scores=payload.scores,
                notes=payload.notes,
                total_score=round(weighted_sum, 4),
                normalized_score=normalized_score,
                created_at=_utc_now(),
            )
            state.assessments[assessment.id] = assessment
            return assessment

    async def list_assessments(
        self,
        tryout_id: str,
        week: Optional[int] = None,
        player_id: Optional[str] = None,
        pod_id: Optional[str] = None,
    ) -> List[Assessment]:
        async with self._lock:
            state = self._get_state(tryout_id)
            assessments = list(state.assessments.values())
            if week is not None:
                assessments = [assessment for assessment in assessments if assessment.week == week]
            if player_id is not None:
                assessments = [
                    assessment
                    for assessment in assessments
                    if assessment.player_id == player_id
                ]
            if pod_id is not None:
                assessments = [
                    assessment
                    for assessment in assessments
                    if assessment.pod_id == pod_id
                ]
            return assessments

    async def get_rankings(
        self,
        tryout_id: str,
        include_incomplete: bool,
        group_size: Optional[int],
        tier_count: Optional[int],
    ) -> RankingResponse:
        async with self._lock:
            state = self._get_state(tryout_id)

            if group_size and tier_count:
                raise ValidationError("Provide either group_size or tier_count, not both.")

            if group_size is not None and group_size <= 0:
                raise ValidationError("group_size must be greater than zero.")

            if tier_count is not None and tier_count <= 0:
                raise ValidationError("tier_count must be greater than zero.")

            assessments_by_player: Dict[str, List[Assessment]] = defaultdict(list)
            for assessment in state.assessments.values():
                assessments_by_player[assessment.player_id].append(assessment)

            raw_rankings = []
            for player in state.players.values():
                assessments = assessments_by_player.get(player.id, [])
                if not include_incomplete and not assessments:
                    continue

                overall_score = 0.0
                if assessments:
                    overall_score = round(
                        sum(assessment.normalized_score for assessment in assessments)
                        / len(assessments),
                        2,
                    )

                weeks_completed = len({assessment.week for assessment in assessments})
                criteria_averages = self._build_criterion_averages(
                    state.criteria, assessments
                )
                raw_rankings.append(
                    {
                        "player_id": player.id,
                        "player_name": f"{player.first_name} {player.last_name}",
                        "team_id": player.team_id,
                        "overall_score": overall_score,
                        "assessments_completed": len(assessments),
                        "weeks_completed": weeks_completed,
                        "is_complete": weeks_completed == state.tryout.weeks,
                        "criteria_averages": criteria_averages,
                    }
                )

            raw_rankings.sort(
                key=lambda item: (
                    -item["overall_score"],
                    item["player_name"].lower(),
                    item["player_id"],
                )
            )

            rankings = [
                PlayerRanking(**item, rank=index + 1)
                for index, item in enumerate(raw_rankings)
            ]

            groups: Optional[List[RankingGroup]] = None
            if group_size is not None:
                groups = []
                for index in range(0, len(rankings), group_size):
                    group_players = rankings[index : index + group_size]
                    groups.append(
                        RankingGroup(
                            label=f"Group {len(groups) + 1}",
                            player_ids=[ranking.player_id for ranking in group_players],
                        )
                    )
            elif tier_count is not None:
                if tier_count > len(rankings):
                    raise ValidationError(
                        "tier_count cannot exceed the number of ranked players."
                    )
                groups = []
                base_size = len(rankings) // tier_count if tier_count else 0
                remainder = len(rankings) % tier_count if tier_count else 0
                start_index = 0
                for tier_index in range(tier_count):
                    size = base_size + (1 if tier_index < remainder else 0)
                    group_players = rankings[start_index : start_index + size]
                    groups.append(
                        RankingGroup(
                            label=f"Tier {tier_index + 1}",
                            player_ids=[ranking.player_id for ranking in group_players],
                        )
                    )
                    start_index += size

            return RankingResponse(
                tryout_id=tryout_id, rankings=rankings, groups=groups
            )

    @staticmethod
    def _build_criterion_averages(
        criteria: Dict[str, Criterion],
        assessments: List[Assessment],
    ) -> List[CriterionAverage]:
        scores_by_criterion: Dict[str, List[float]] = {
            criterion_id: [] for criterion_id in criteria
        }
        for assessment in assessments:
            for score in assessment.scores:
                if score.criterion_id in scores_by_criterion:
                    scores_by_criterion[score.criterion_id].append(score.score)

        averages = []
        for criterion in criteria.values():
            scores = scores_by_criterion.get(criterion.id, [])
            average_score = round(sum(scores) / len(scores), 2) if scores else 0.0
            averages.append(
                CriterionAverage(
                    criterion_id=criterion.id,
                    name=criterion.name,
                    average_score=average_score,
                    max_score=criterion.max_score,
                    weight=criterion.weight,
                )
            )
        averages.sort(key=lambda item: item.name.lower())
        return averages


tryout_store = TryoutStore()
