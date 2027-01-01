"""Testes do desdobramento com garantia (covering design)."""

from itertools import combinations

import pytest

from mega_sena.ml import wheels


def test_parse_pool_valido() -> None:
    assert wheels.parse_pool("1 7 13 19 25 31 37") == [1, 7, 13, 19, 25, 31, 37]


def test_parse_pool_rejeita_pequeno() -> None:
    with pytest.raises(ValueError):
        wheels.parse_pool("1 2 3 4 5 6")


def test_parse_pool_rejeita_fora_de_faixa() -> None:
    with pytest.raises(ValueError):
        wheels.parse_pool("1 2 3 4 5 6 61")


def test_covering_garante_quadra_para_pool_de_10() -> None:
    pool = [1, 7, 13, 19, 25, 31, 37, 43, 49, 55]
    jogos = wheels.covering_design(pool, garantia=4, seed=1)
    assert jogos
    assert wheels.verifica_garantia(jogos, pool, 4)


def test_covering_garante_quina_para_pool_de_9() -> None:
    pool = [2, 9, 16, 23, 30, 37, 44, 51, 58]
    jogos = wheels.covering_design(pool, garantia=5, seed=1)
    assert wheels.verifica_garantia(jogos, pool, 5)


def test_covering_mais_barato_que_fechado() -> None:
    pool = list(range(1, 13))  # 12 dezenas
    jogos = wheels.covering_design(pool, garantia=4, seed=3)
    assert len(jogos) < wheels.custo_multiplo_fechado(12)


def test_covering_jogos_sao_subconjuntos_do_pool() -> None:
    pool = [3, 8, 14, 21, 29, 35, 42, 48]
    jogos = wheels.covering_design(pool, garantia=4, seed=0)
    for jogo in jogos:
        assert len(jogo) == 6
        assert set(jogo) <= set(pool)
        assert jogo == sorted(jogo)


def test_covering_garantia_empirica_quadra() -> None:
    """Se 4 sorteadas caem no pool, algum jogo acerta >= 4 (todas as 4-combos)."""
    pool = [1, 7, 13, 19, 25, 31, 37, 43, 49, 55]
    jogos = wheels.covering_design(pool, garantia=4, seed=7)
    for quatro in combinations(pool, 4):
        # Simula sorteio: 4 dentro do pool + 2 fora dele.
        sorteio = list(quatro) + [60, 59]
        assert wheels.melhor_acerto(jogos, sorteio) >= 4


def test_covering_reproducivel() -> None:
    pool = list(range(1, 11))
    assert wheels.covering_design(pool, garantia=4, seed=5) == wheels.covering_design(
        pool, garantia=4, seed=5
    )


def test_covering_rejeita_pool_pequeno() -> None:
    with pytest.raises(ValueError):
        wheels.covering_design([1, 2, 3, 4, 5, 6], garantia=4)


def test_covering_rejeita_garantia_invalida() -> None:
    with pytest.raises(ValueError):
        wheels.covering_design(list(range(1, 11)), garantia=7)


def test_melhor_acerto_vazio() -> None:
    assert wheels.melhor_acerto([], [1, 2, 3, 4, 5, 6]) == 0


def test_cli_roda() -> None:
    assert wheels.main(["--pool", "1 7 13 19 25 31 37 43 49 55", "--garantia", "4"]) == 0


def test_cli_pool_invalido_retorna_erro() -> None:
    assert wheels.main(["--pool", "1 2 3"]) == 1
