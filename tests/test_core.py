"""Testes do núcleo de geração de combinações."""

import pytest

from mega_sena.core import (
    METHODS,
    SorteadorMegaSena,
    combinacoes_possiveis,
    probabilidade_acerto,
    score_anti_divisao,
)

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


def test_combinacoes_possiveis_padrao() -> None:
    assert combinacoes_possiveis() == 50_063_860
    assert combinacoes_possiveis(7, 6) == 7


def test_probabilidade_acerto_sena_simples() -> None:
    assert probabilidade_acerto(6, 6) == pytest.approx(1 / 50_063_860)


def test_probabilidade_acerto_soma_um() -> None:
    total = sum(probabilidade_acerto(10, m) for m in range(7))
    assert total == pytest.approx(1.0)


def test_probabilidade_acerto_melhora_com_mais_dezenas() -> None:
    assert probabilidade_acerto(10, 6) > probabilidade_acerto(6, 6)


@pytest.mark.parametrize("k,acertos", [(5, 3), (21, 3), (6, 7), (6, -1)])
def test_probabilidade_acerto_rejeita_fora_dos_limites(k: int, acertos: int) -> None:
    with pytest.raises(ValueError):
        probabilidade_acerto(k, acertos)


def test_score_anti_divisao_limites() -> None:
    assert 0.0 <= score_anti_divisao([2, 9, 17, 34, 46, 58]) <= 1.0


def test_score_anti_divisao_penaliza_progressao() -> None:
    progressao = score_anti_divisao([5, 10, 15, 20, 25, 30])
    espalhado = score_anti_divisao([3, 17, 28, 39, 44, 58])
    assert progressao < espalhado


def test_score_anti_divisao_penaliza_datas() -> None:
    datas = score_anti_divisao([1, 2, 7, 12, 19, 25])
    assert datas < 1.0


def test_gerar_anti_divisao_retorna_validas(generator: SorteadorMegaSena) -> None:
    combos = generator.gerar_anti_divisao(num_combinations=3, oversample=50)
    assert len(combos) == 3
    for combo in combos:
        assert len(set(combo)) == 6
        assert all(1 <= num <= 60 for num in combo)
        assert combo == sorted(combo)


def test_gerar_anti_divisao_ordenado_por_score(generator: SorteadorMegaSena) -> None:
    combos = generator.gerar_anti_divisao(num_combinations=5, oversample=100)
    scores = [score_anti_divisao(c) for c in combos]
    assert scores == sorted(scores, reverse=True)


def test_gerar_anti_divisao_rejeita_zero(generator: SorteadorMegaSena) -> None:
    with pytest.raises(ValueError):
        generator.gerar_anti_divisao(num_combinations=0)
