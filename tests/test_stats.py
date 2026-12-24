"""Testes das funções estatísticas."""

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
