"""The placement test (ADR 0009): listening sets the level, speaking is recorded."""

from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from echopath.core.clock import Clock, utcnow
from echopath.core.errors import AppError
from echopath.modules.curriculum.exercise_types import public_payload
from echopath.modules.curriculum.schemas import PlacementBank, PlacementItem
from echopath.modules.curriculum.service import CurriculumService
from echopath.modules.identity.models import UserStatus
from echopath.modules.identity.service import IdentityService
from echopath.modules.learning.grading import grade
from echopath.modules.onboarding import placement_rules as rules
from echopath.modules.onboarding import repository
from echopath.modules.onboarding.models import LearnerProfile, PlacementTest
from echopath.modules.onboarding.placement_schemas import (
    PlacementAnswerIn,
    PlacementAnswerOut,
    PlacementItemOut,
    PlacementOut,
    PlacementResultOut,
)

IN_PROGRESS = "in_progress"
COMPLETED = "completed"
SKIPPED = "skipped"


def _item_out(item: PlacementItem) -> PlacementItemOut:
    return PlacementItemOut(
        id=item.id, type=item.type, payload=public_payload(item.type, item.payload)
    )


def _listening_scores(test: PlacementTest, bank: PlacementBank) -> list[tuple[str, float]]:
    """(level, score) of every listening item. Unanswered items count as 0."""
    return [
        (item.level or "B1", float(test.answers.get(item.id, {}).get("score", 0.0)))
        for item in bank.listening
    ]


def _listening_done(test: PlacementTest, bank: PlacementBank) -> bool:
    """True when every item is answered, or a fully answered band was failed."""
    by_band: dict[str, list[float | None]] = {}
    for item in bank.listening:
        answer = test.answers.get(item.id)
        by_band.setdefault(item.level or "B1", []).append(answer["score"] if answer else None)
    for band in rules.BANDS:
        scores = by_band.get(band)
        if not scores:
            continue
        if any(score is None for score in scores):
            return False
        values = [score for score in scores if score is not None]
        if sum(values) / len(values) < rules.PASS_MARK:
            return True
    return True


def _new_test_from(latest: PlacementTest | None) -> datetime | None:
    """When the next test may start; None when it may start now (or nothing was taken)."""
    if latest is None or latest.status == SKIPPED:
        return None
    if latest.retake_after is not None:
        return latest.retake_after
    if latest.completed_at is not None:
        return latest.completed_at + rules.RETAKE_AFTER
    return None


class PlacementService:
    def __init__(
        self,
        session: AsyncSession,
        curriculum: CurriculumService,
        identity: IdentityService,
        clock: Clock = utcnow,
    ) -> None:
        self._session = session
        self._curriculum = curriculum
        self._identity = identity
        self._clock = clock

    async def current(self, user_id: UUID) -> PlacementOut:
        test = await repository.latest_placement(self._session, user_id)
        if test is None:
            raise AppError("placement_not_found", "You have not started the placement test.", 404)
        return await self._out(test)

    async def start(self, user_id: UUID, user_status: str) -> PlacementOut:
        """Start the test, or resume the one in progress.

        A learner who skipped it can take it at any time; one with a result, after the wait
        (ADR 0009: the result is provisional and can be repeated).
        """
        profile = await self._require_profile(user_id)
        latest = await repository.latest_placement(self._session, user_id)
        if latest is not None and latest.status == IN_PROGRESS:
            return await self._out(latest)
        wait_until = _new_test_from(latest)
        if wait_until is not None and self._clock() < wait_until:
            raise AppError(
                "retake_not_yet",
                "You can take the test again later.",
                409,
                {"retake_after": wait_until.isoformat()},
            )
        now = self._clock()
        bank = await self._bank(profile.domain_id)
        test = PlacementTest(
            user_id=user_id,
            status=IN_PROGRESS,
            domain_id=profile.domain_id,
            bank_version=bank.version,
            answers={},
            started_at=now,
        )
        self._session.add(test)
        await self._session.commit()
        return await self._out(test, bank)

    async def answer(
        self, user_id: UUID, test_id: UUID, body: PlacementAnswerIn
    ) -> PlacementAnswerOut:
        test = await self._require_test(user_id, test_id, in_progress=True, lock=True)
        bank = await self._bank(test.domain_id)
        items = {item.id: item for item in [*bank.listening, *bank.speaking]}
        item = items.get(body.item_id)
        if item is None:
            raise AppError("item_not_found", "That question is not part of this test.", 404)
        if body.item_id not in test.answers:
            # The first answer counts: there is no feedback, so a second try adds nothing.
            evaluation, speaking = grade(
                item.type, item.payload, body.answer, body.speaking_seconds
            )
            test.answers = {
                **test.answers,
                body.item_id: {
                    "score": evaluation.score,
                    "skipped": bool(body.answer.get("skipped", False)),
                    "speaking_seconds": round(speaking, 2),
                },
            }
            await self._session.commit()
        return PlacementAnswerOut(item_id=body.item_id, listening_done=_listening_done(test, bank))

    async def complete(self, user_id: UUID, test_id: UUID, user_status: str) -> PlacementOut:
        test = await self._require_test(user_id, test_id, in_progress=False, lock=True)
        if test.status != IN_PROGRESS:
            return await self._out(test)
        bank = await self._bank(test.domain_id)
        if not _listening_done(test, bank):
            raise AppError("placement_unfinished", "Answer the listening questions first.", 409)
        scores = _listening_scores(test, bank)
        level = rules.placement_level(scores)
        now = self._clock()
        test.status = COMPLETED
        test.result_level = level
        test.listening_score = round(sum(score for _, score in scores) / len(scores), 3)
        test.completed_at = now
        admitted = rules.is_admitted(level)
        placed_before = user_status == UserStatus.ACTIVE
        if admitted:
            profile = await self._require_profile(user_id)
            self._place(profile, level, only_up=placed_before)
        else:
            test.retake_after = now + rules.RETAKE_AFTER
        if not placed_before:
            # A learner already learning keeps learning, whatever a retake says.
            await self._identity.record_placement(user_id, admitted=admitted)
        await self._session.commit()
        return await self._out(test, bank)

    async def skip(self, user_id: UUID, user_status: str) -> PlacementOut:
        """Start at Stage 1 without the test."""
        profile = await self._require_profile(user_id)
        if user_status != UserStatus.PENDING_PLACEMENT:
            raise AppError("already_placed", "You already have a starting point.", 409)
        test = await repository.latest_placement(self._session, user_id)
        now = self._clock()
        if test is None or test.status != IN_PROGRESS:
            test = PlacementTest(
                user_id=user_id, domain_id=profile.domain_id, answers={}, started_at=now
            )
            self._session.add(test)
        test.status = SKIPPED
        test.completed_at = now
        self._place(profile, None)
        await self._identity.record_placement(user_id, admitted=True)
        await self._session.commit()
        return await self._out(test)

    @staticmethod
    def _place(profile: LearnerProfile, level: str | None, *, only_up: bool = False) -> None:
        """Sets the starting stage. A retake only moves it up: progress is never taken away."""
        stage = rules.start_stage(level)
        if only_up and profile.start_stage is not None and stage <= profile.start_stage:
            return
        profile.start_stage = stage
        profile.placement_level = level
        if level == "C1":
            profile.target_level = "C2"

    async def _out(self, test: PlacementTest, bank: PlacementBank | None = None) -> PlacementOut:
        listening: list[PlacementItemOut] = []
        speaking: list[PlacementItemOut] = []
        done = True
        if test.status == IN_PROGRESS:
            bank = bank or await self._bank(test.domain_id)
            listening = [_item_out(item) for item in bank.listening]
            speaking = [_item_out(item) for item in bank.speaking]
            done = _listening_done(test, bank)
        wait_until = None if test.status == IN_PROGRESS else _new_test_from(test)
        return PlacementOut(
            id=test.id,
            status=test.status,
            listening=listening,
            speaking=speaking,
            answered=list(test.answers),
            listening_done=done,
            result=await self._result(test),
            can_start_new=test.status != IN_PROGRESS
            and (wait_until is None or self._clock() >= wait_until),
            new_test_from=wait_until,
        )

    async def _result(self, test: PlacementTest) -> PlacementResultOut | None:
        if test.status != COMPLETED or test.result_level is None:
            return None
        admitted = rules.is_admitted(test.result_level)
        stage = (
            await self._curriculum.stage_at(rules.start_stage(test.result_level))
            if admitted
            else None
        )
        return PlacementResultOut(
            level=test.result_level,
            admitted=admitted,
            provisional=True,
            start_stage=stage,
            target_level=("C2" if test.result_level == "C1" else None) if admitted else None,
            retake_after=test.retake_after,
            can_retake=(
                not admitted
                and test.retake_after is not None
                and self._clock() >= test.retake_after
            ),
        )

    async def _bank(self, domain_id: str) -> PlacementBank:
        bank = await self._curriculum.placement_bank(domain_id)
        if bank is None:
            raise AppError(
                "placement_unavailable", "There is no placement test for your area yet.", 409
            )
        return bank

    async def _require_profile(self, user_id: UUID) -> LearnerProfile:
        profile = await repository.get_profile(self._session, user_id)
        if profile is None:
            raise AppError("profile_not_found", "Set up your learning profile first.", 404)
        return profile

    async def _require_test(
        self, user_id: UUID, test_id: UUID, *, in_progress: bool, lock: bool = False
    ) -> PlacementTest:
        test = await repository.get_placement(self._session, test_id, for_update=lock)
        if test is None or test.user_id != user_id:
            raise AppError("placement_not_found", "That placement test does not exist.", 404)
        if in_progress and test.status != IN_PROGRESS:
            raise AppError("placement_finished", "This placement test is already finished.", 409)
        return test
