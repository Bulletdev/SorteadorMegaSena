"""Testes do núcleo de geração de combinações."""

import pytest

from mega_sena.core import METHODS, SorteadorMegaSena

SAMPLE = [
    [1, 2, 3, 4, 5, 6],
    [5, 6, 7, 8, 9, 10],
    [10, 20, 30, 40, 50, 60],
    [1, 10, 20, 30, 40, 50],
]


@pytest.fixture
def generator() -> SorteadorMegaSena:
    return SorteadorMegaSena(historical_results=SAMPLE)


@pytest.mark.parametrize("method", METHODS)
def test_generate_returns_valid_combinations(generator: SorteadorMegaSena, method: str) -> None:
    combos = generator.generate_combinations(method=method, num_combinations=5)
    assert len(combos) == 5
    for combo in combos:
        assert len(combo) == 6
        assert len(set(combo)) == 6
        assert all(1 <= num <= 60 for num in combo)
        assert combo == sorted(combo)


def test_invalid_method_raises(generator: SorteadorMegaSena) -> None:
    with pytest.raises(ValueError):
        generator.generate_combinations(method="inexistente")


def test_zero_combinations_raises(generator: SorteadorMegaSena) -> None:
    with pytest.raises(ValueError):
        generator.generate_combinations(num_combinations=0)


def test_validation_rejects_wrong_size() -> None:
    with pytest.raises(ValueError):
        SorteadorMegaSena(historical_results=[[1, 2, 3]])


def test_validation_rejects_out_of_range() -> None:
    with pytest.raises(ValueError):
        SorteadorMegaSena(historical_results=[[1, 2, 3, 4, 5, 61]])


def test_validation_rejects_duplicates() -> None:
    with pytest.raises(ValueError):
        SorteadorMegaSena(historical_results=[[1, 1, 2, 3, 4, 5]])


def test_validation_rejects_empty() -> None:
    with pytest.raises(ValueError):
        SorteadorMegaSena(historical_results=[])


def test_analyze_combinations(generator: SorteadorMegaSena) -> None:
    combos = [[1, 2, 3, 4, 5, 6], [1, 2, 3, 4, 5, 6], [10, 20, 30, 40, 50, 60]]
    analysis = generator.analyze_combinations(combos)
    assert analysis["total_combinations"] == 3
    assert analysis["unique_combinations"] == 2
    assert analysis["frequency_analysis"][1] == 2


def test_analyze_empty(generator: SorteadorMegaSena) -> None:
    analysis = generator.analyze_combinations([])
    assert analysis["total_combinations"] == 0
    assert analysis["frequency_analysis"] == {}


def test_default_loads_real_history() -> None:
    generator = SorteadorMegaSena()
    assert len(generator.historical_results) > 3000
