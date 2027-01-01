"""Testes do valor esperado e do índice de acúmulo."""

import pytest

from mega_sena.ml import ev


def test_ponto_equilibrio_padrao() -> None:
    assert ev.ponto_equilibrio(6.0) == pytest.approx(6 * 50_063_860)


def test_indice_acumulo_abaixo_e_acima() -> None:
    equilibrio = ev.ponto_equilibrio(6.0)
    assert ev.indice_acumulo(equilibrio / 2, 6.0) == pytest.approx(0.5)
    assert ev.indice_acumulo(equilibrio * 2, 6.0) == pytest.approx(2.0)


def test_ganhadores_esperados_nao_negativo() -> None:
    assert ev.ganhadores_esperados(1 / 50_063_860, 50_063_860) == pytest.approx(1.0)


def test_premio_dividido_cheio_sem_concorrencia() -> None:
    assert ev.premio_medio_dividido(1_000_000, 0.0) == 1_000_000


def test_premio_dividido_reduz_com_concorrencia() -> None:
    cheio = ev.premio_medio_dividido(1_000_000, 0.0)
    dividido = ev.premio_medio_dividido(1_000_000, 3.0)
    assert dividido < cheio
    assert dividido > 0


def test_valor_esperado_estrutura() -> None:
    resultado = ev.valor_esperado({6: 100_000_000}, apostas=50_000_000, custo=6.0)
    assert "ev" in resultado
    assert "retorno" in resultado
    assert resultado["custo"] == 6.0


def test_valor_esperado_sobe_com_premio_maior() -> None:
    menor = ev.valor_esperado({6: 50_000_000}, apostas=10_000_000)["ev"]
    maior = ev.valor_esperado({6: 500_000_000}, apostas=10_000_000)["ev"]
    assert maior > menor


def test_valor_esperado_cai_com_mais_apostas() -> None:
    poucas = ev.valor_esperado({6: 200_000_000}, apostas=1_000_000)["ev"]
    muitas = ev.valor_esperado({6: 200_000_000}, apostas=200_000_000)["ev"]
    assert muitas < poucas


def test_cli_roda() -> None:
    assert ev.main(["--premio", "200000000", "--custo", "6", "--apostas", "100000000"]) == 0


def test_cli_com_faixas_secundarias() -> None:
    assert ev.main(
        ["--premio", "200000000", "--quina", "5000000", "--quadra", "3000000"]
    ) == 0
