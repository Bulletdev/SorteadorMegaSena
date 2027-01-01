"""Testes da simulação de Monte Carlo e do teste de colisão."""

import pytest

from mega_sena.ml import simulate


def test_parse_combo_valid() -> None:
    assert simulate.parse_combo("9 10 22 39 53 57") == [9, 10, 22, 39, 53, 57]


def test_parse_combo_rejects_wrong_count() -> None:
    with pytest.raises(ValueError):
        simulate.parse_combo("1 2 3")


def test_parse_combo_rejects_out_of_range() -> None:
    with pytest.raises(ValueError):
        simulate.parse_combo("1 2 3 4 5 61")


def test_parse_combo_dedupes() -> None:
    with pytest.raises(ValueError):
        simulate.parse_combo("1 1 2 3 4 5")


def test_simulate_matches_total_equals_draws() -> None:
    counts = simulate.simulate_matches([9, 10, 22, 39, 53, 57], 1000, seed=42)
    assert sum(counts.values()) == 1000
    assert all(0 <= hits <= 6 for hits in counts)


def test_simulate_matches_reproducible() -> None:
    combo = [1, 2, 3, 4, 5, 6]
    first = simulate.simulate_matches(combo, 500, seed=7)
    second = simulate.simulate_matches(combo, 500, seed=7)
    assert first == second


def test_theoretical_counts_sum_to_draws() -> None:
    expected = simulate.theoretical_counts(9999)
    assert round(sum(expected.values()), 6) == 9999


def test_collision_probability_monotonic() -> None:
    assert simulate.collision_probability(100) < simulate.collision_probability(9999)
    assert 0 <= simulate.collision_probability(9999) <= 1


def test_collision_experiment_shape() -> None:
    with_repeat, total = simulate.collision_experiment(200, trials=3, seed=1)
    assert 0 <= with_repeat <= 3
    assert total >= 0


def test_real_history_has_no_duplicates() -> None:
    repeats, total = simulate.real_duplicates()
    assert total > 3000
    assert repeats == {}


def test_cli_combo_runs() -> None:
    args = ["combo", "--numbers", "9 10 22 39 53 57", "--draws", "200", "--seed", "1"]
    assert simulate.main(args) == 0


def test_cli_invalid_combo_returns_error() -> None:
    assert simulate.main(["combo", "--numbers", "1 2 3", "--draws", "10"]) == 1
