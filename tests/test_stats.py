"""Testes das funções estatísticas."""

import pytest

from mega_sena import stats

DRAWS = [
    [1, 2, 3, 4, 5, 6],
    [1, 2, 3, 10, 20, 30],
    [1, 2, 40, 50, 55, 60],
]


def test_frequency_counts() -> None:
    counts = stats.frequency(DRAWS)
    assert counts[1] == 3
    assert counts[2] == 3
    assert counts[3] == 2
    assert counts[60] == 1


def test_frequency_full_covers_all_numbers() -> None:
    full = stats.frequency_full(DRAWS)
    assert len(full) == 60
    assert full[7] == 0


def test_most_frequent() -> None:
    top = dict(stats.most_frequent(DRAWS, top=2))
    assert set(top) == {1, 2}


def test_least_frequent_includes_never_drawn() -> None:
    least = dict(stats.least_frequent(DRAWS, top=3))
    assert all(freq == 0 for freq in least.values())


def test_overdue_orders_by_absence() -> None:
    result = stats.overdue(DRAWS, top=1)
    assert result[0][1] >= 1


def test_even_odd_ratio_sums_to_one() -> None:
    ratio = stats.even_odd_ratio(DRAWS)
    assert round(ratio["pares"] + ratio["impares"], 4) == 1.0


def test_sum_distribution() -> None:
    dist = stats.sum_distribution(DRAWS)
    assert dist["min"] == sum(DRAWS[0])
    assert dist["max"] == sum(DRAWS[2])


def test_empty_inputs() -> None:
    assert stats.frequency([]) == stats.Counter()
    assert stats.even_odd_ratio([]) == {"pares": 0.0, "impares": 0.0}
    assert stats.sum_distribution([])["media"] == 0.0


def test_parity_distribution_counts() -> None:
    dist = stats.parity_distribution(DRAWS)
    # [1,2,3,4,5,6] -> 3P/3I; [1,2,3,10,20,30] -> 4P/2I; [1,2,40,50,55,60] -> 4P/2I
    assert dist["4P/2I"] == 2
    assert dist["3P/3I"] == 1
    assert sum(dist.values()) == len(DRAWS)


def test_soma_central() -> None:
    assert stats.soma_central([10, 20, 30, 40, 50, 33]) is True
    assert stats.soma_central([1, 2, 3, 4, 5, 6]) is False
    assert stats.soma_central([55, 56, 57, 58, 59, 60]) is False


def test_chi_square_uniform_is_not_significant() -> None:
    # Cada dezena sai exatamente uma vez a cada 10 sorteios: desvio zero.
    draws = [[a, a + 10, a + 20, a + 30, a + 40, a + 50] for a in range(1, 11)]
    result = stats.chi_square_uniformity(draws)
    assert result["chi2"] == pytest.approx(0.0)
    assert result["esperado"] == pytest.approx(1.0)
    assert result["significativo"] is False


def test_chi_square_detects_skew() -> None:
    draws = [[1, 2, 3, 4, 5, 6]] * 100
    result = stats.chi_square_uniformity(draws)
    assert result["significativo"] is True
    assert result["chi2"] > result["valor_critico"]


def test_chi_square_empty() -> None:
    result = stats.chi_square_uniformity([])
    assert result["chi2"] == 0.0
    assert result["significativo"] is False
