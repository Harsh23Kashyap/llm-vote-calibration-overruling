import os
import sys

import numpy as np
import pytest

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, os.path.join(PKG, "scripts"))

import run_extension as rx  # noqa: E402
import thrift_calib as tc  # noqa: E402


def test_single_model_pa_is_its_success_probability():
    assert tc.pa_independent([0.7]) == pytest.approx(0.7)


def test_three_equal_models_give_majority_vote_probability():
    p = 0.8
    assert tc.pa_independent([p, p, p]) == pytest.approx(p ** 3 + 3 * p ** 2 * (1 - p))


def test_two_unequal_models_follow_the_stronger_one():
    assert tc.pa_independent([0.9, 0.6]) == pytest.approx(0.9)


def test_tie_scores_half():
    rows = np.array([[True, False]])
    assert tc.vote_score(rows, np.array([1.0, 1.0]))[0] == 0.5


def test_perfectly_correlated_errors_break_the_independent_estimate():
    rows = np.array([[True] * 3] * 8 + [[False] * 3] * 2)
    p = np.array([0.8, 0.8, 0.8])
    assert tc.pa_empirical(rows, p) == pytest.approx(0.8)
    assert tc.pa_independent(p) > 0.85


def test_select_respects_budget_and_falls_back_to_one_model():
    p = np.array([0.9, 0.8, 0.85])
    cost = np.array([5.0, 1.0, 1.0])

    def pa(s):
        return tc.pa_independent(p[s])

    chosen = tc.select(p, cost, 2.5, pa)
    assert cost[chosen].sum() <= 2.5
    assert tc.select(p, cost, 1.0, pa) == [2]
    assert tc.select(p, cost, 0.5, pa) == []


def test_error_phi_is_one_for_identical_error_patterns():
    rows = np.array([[True, True], [False, False], [True, True], [False, False]])
    mean_phi, _ = tc.error_phi(rows)
    assert mean_phi == pytest.approx(1.0)


def test_runner_refuses_without_seal(tmp_path):
    assert rx.seal_problems(str(tmp_path)) == ["no seal: results/freeze.json is missing"]


def test_runner_reports_a_changed_sealed_file(tmp_path):
    from prt import integrity

    (tmp_path / "PROTOCOL.md").write_text("a")
    integrity.seal(str(tmp_path), ["PROTOCOL.md"])
    assert rx.seal_problems(str(tmp_path)) == []
    (tmp_path / "PROTOCOL.md").write_text("b")
    assert rx.seal_problems(str(tmp_path)) == ["changed: PROTOCOL.md"]


def test_test_run_directory_is_never_reused(tmp_path):
    rx.new_run_dir(str(tmp_path), "test")
    with pytest.raises(FileExistsError):
        rx.new_run_dir(str(tmp_path), "test")
    first, second = rx.new_run_dir(str(tmp_path), "dev"), rx.new_run_dir(str(tmp_path), "dev")
    assert first != second


def test_mcnemar_exact_needs_six_one_sided_pairs():
    assert rx.mcnemar_exact(0, 5) == pytest.approx(0.0625)
    assert rx.mcnemar_exact(0, 6) == pytest.approx(0.03125)


def test_runner_rejects_inputs_whose_hash_changed(tmp_path):
    for name in rx.INPUT_SHA256:
        (tmp_path / name).write_text("not the released file")
    assert len(rx.input_problems(str(tmp_path))) == 3
