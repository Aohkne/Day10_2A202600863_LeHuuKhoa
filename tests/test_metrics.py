from __future__ import annotations

from evaluation.metrics import _token_f1


def test_identical_strings_score_one():
    assert _token_f1("the quick brown fox", "the quick brown fox") == 1.0


def test_disjoint_strings_score_zero():
    assert _token_f1("alpha beta gamma", "delta epsilon zeta") == 0.0


def test_partial_overlap_between_zero_and_one():
    score = _token_f1("the quick brown fox jumps", "the quick brown cat runs")
    assert 0.0 < score < 1.0


def test_empty_reference_or_prediction_scores_zero():
    assert _token_f1("", "some answer") == 0.0
    assert _token_f1("some reference", "") == 0.0
    assert _token_f1("", "") == 0.0


def test_is_case_and_whitespace_insensitive():
    assert _token_f1("Hello   World", "hello world") == 1.0
