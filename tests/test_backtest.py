"""Testes do backtester walk-forward."""

from __future__ import annotations

from collections import Counter

from mega_sena.data import COMBINATION_SIZE, MAX_NUMBER, MIN_NUMBER, load_draws
from mega_sena.ml.backtest import (
    ESTRATEGIAS,
    baseline_aleatorio,
    evidencia_anti_divisao,
    probabilidade_exatos,
    resumo_acertos,
    walk_forward,
)

DRAWS = load_draws()


def test_probabilidade_exatos_soma_um():
    """As probabilidades de 0 a 6 acertos somam 1 (distribuicao completa)."""
    total = sum(probabilidade_exatos(m) for m in range(7))
    assert abs(total - 1.0) < 1e-9


def test_probabilidade_sena():
    """P(6 acertos) e 1 em 50.063.860."""
    assert abs(probabilidade_exatos(6) - 1 / 50_063_860) < 1e-18


def test_baseline_media_acertos():
    """A media teorica de acertos de uma aposta aleatoria e 0.6 (= 6 * 6/60)."""
    base = baseline_aleatorio()
    assert abs(base["media_acertos"] - 0.6) < 1e-9
    assert base["pct_sena"] > 0


def test_estrategias_geram_aposta_valida():
    """Toda estrategia devolve 6 dezenas distintas dentro de 1..60."""
    acertos = walk_forward(DRAWS, janela=10)
    for nome, estrategia in ESTRATEGIAS.items():
        assert nome in acertos
        freq = Counter({n: n for n in range(1, 61)})
        atrasos = {n: n for n in range(MIN_NUMBER, MAX_NUMBER + 1)}
        aposta = estrategia(freq, atrasos)
        assert len(aposta) == COMBINATION_SIZE
        assert len(set(aposta)) == COMBINATION_SIZE
        assert all(MIN_NUMBER <= d <= MAX_NUMBER for d in aposta)


def test_walk_forward_tamanho_janela():
    """O backtest produz um acerto por sorteio testado, para cada estrategia."""
    janela = 50
    acertos = walk_forward(DRAWS, janela=janela)
    for hits in acertos.values():
        assert len(hits) == janela
        assert all(0 <= h <= COMBINATION_SIZE for h in hits)


def test_walk_forward_nao_supera_aleatorio_em_quina():
    """Evidencia central: nenhuma estrategia faz quina no backtest (nao preve)."""
    acertos = walk_forward(DRAWS, janela=500)
    for hits in acertos.values():
        assert max(hits) < 5  # nenhuma quina nem sena em 500 sorteios


def test_resumo_acertos():
    """O resumo calcula media e taxas por faixa corretamente."""
    resumo = resumo_acertos([0, 2, 4, 6])
    assert resumo["apostas"] == 4
    assert resumo["media_acertos"] == 3.0
    assert resumo["pct_quadra"] == 50.0  # 4 e 6 acertos
    assert resumo["pct_quina"] == 25.0  # so o 6
    assert resumo["pct_sena"] == 25.0


def test_resumo_acertos_vazio():
    """Resumo de lista vazia nao quebra."""
    resumo = resumo_acertos([])
    assert resumo["apostas"] == 0
    assert resumo["media_acertos"] == 0.0


def test_evidencia_anti_divisao_estrutura():
    """A evidencia retorna as medias de ganhadores dos dois grupos."""
    dados = evidencia_anti_divisao(DRAWS)
    assert dados["sorteios"] > 0
    assert "populares_media_ganhadores" in dados
    assert "impopulares_media_ganhadores" in dados
    assert dados["populares_qtd"] + dados["impopulares_qtd"] == dados["sorteios"]
