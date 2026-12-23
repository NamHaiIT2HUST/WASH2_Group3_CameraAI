import pytest

from src.safesight.user_test import review_times, sus_score, truth_for


def test_sus_score_standard_cases():
    assert sus_score([5, 1] * 5) == 100 and sus_score([1, 5] * 5) == 0 and sus_score([3] * 10) == 50
    with pytest.raises(ValueError):
        sus_score([3] * 9)


def test_truth_rules_and_review_times():
    assert truth_for("pexels-5434217", "missing:helmet", False) == "nhầm"
    assert truth_for("pexels-8964293", "missing:vest", False) == "đúng"
    assert truth_for("pexels-8964293", "missing:helmet", True) == "nhầm"
    assert truth_for("pexels-5100046", "missing:helmet", True) == "đúng"
    assert truth_for("pexels-5100046", "missing:helmet", False) is None
    assert truth_for("pexels-5434217", "intrusion", False) == "đúng"
    d = [{"reviewed_at": 100.0}, {"reviewed_at": None}, {"reviewed_at": 130.0}, {"reviewed_at": 150.0}]
    assert review_times(d) == [30.0, 20.0]
