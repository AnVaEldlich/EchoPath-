from echopath.modules.onboarding.placement_rules import (
    NOT_ADMITTED,
    is_admitted,
    placement_level,
    start_stage,
)


def test_level_is_the_last_band_passed_before_the_first_failed() -> None:
    scores = [("B1", 1.0), ("B1", 0.0), ("B1+", 1.0), ("B1+", 1.0), ("B2", 0.0), ("B2", 0.0)]
    assert placement_level(scores) == "B1+"


def test_a_later_band_does_not_count_after_a_failed_one() -> None:
    scores = [("B1", 1.0), ("B1+", 0.0), ("B2", 1.0), ("C1", 1.0)]
    assert placement_level(scores) == "B1"


def test_failing_b1_is_not_admitted() -> None:
    assert placement_level([("B1", 0.0), ("B1", 0.4), ("B1+", 1.0)]) == NOT_ADMITTED
    assert not is_admitted(NOT_ADMITTED)


def test_partial_dictation_scores_count() -> None:
    assert placement_level([("B1", 0.5), ("B1+", 0.49)]) == "B1"


def test_bands_without_items_are_skipped() -> None:
    assert placement_level([("B1", 1.0), ("B2", 1.0), ("C1", 1.0)]) == "C1"


def test_start_stage_per_level() -> None:
    assert [start_stage(level) for level in ("B1", "B1+", "B2", "B2+", "C1")] == [1, 2, 3, 4, 5]
    assert start_stage(None) == 1
