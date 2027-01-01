"""Backtest walk-forward: usa o historico real como evidencia, nao afirmacao.

A ideia e deixar os dados julgarem cada estrategia, em vez de decretar se ela
funciona. Para cada sorteio da janela de teste, gera uma aposta usando *somente*
os sorteios anteriores a ele (sem espiar o futuro) e conta os acertos contra o
sorteio real. O desempenho e comparado ao baseline aleatorio teorico.

Conclusao esperada (e o projeto nao esconde isso): nenhuma estrategia baseada
em frequencia/atraso supera o acaso de forma consistente, porque o sorteio e
equiprovavel e independente. O backtest existe justamente para *mostrar* esse
limite com numeros, e para impedir que qualquer estrategia nova entre no projeto
alegando uma vantagem que os dados nao sustentam.

Uso:
    python -m mega_sena.ml.backtest --janela 500
    python -m mega_sena.ml.backtest --evidencia   # valida a premissa anti-divisao
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Sequence
from math import comb
from statistics import mean
from typing import Callable

from mega_sena.core import score_anti_divisao
from mega_sena.data import (
    COMBINATION_SIZE,
    MAX_NUMBER,
    MIN_NUMBER,
    Draw,
    load_draws,
)

TOTAL_COMBINACOES = comb(MAX_NUMBER, COMBINATION_SIZE)
JANELA_PADRAO = 500

# Uma estrategia recebe o estado do passado (frequencia acumulada e atraso de
# cada dezena) e devolve uma aposta de 6 dezenas.
Estrategia = Callable[[Counter, dict[int, int]], list[int]]


def _ranking_por_frequencia(freq: Counter) -> list[int]:
    """Dezenas de 1 a 60 ordenadas por frequencia crescente (desempate pelo numero)."""
    return sorted(
        range(MIN_NUMBER, MAX_NUMBER + 1),
        key=lambda dezena: (freq.get(dezena, 0), dezena),
    )


def estrategia_mais_frequentes(freq: Counter, _atrasos: dict[int, int]) -> list[int]:
    """As 6 dezenas que mais sairam ate aqui."""
    return _ranking_por_frequencia(freq)[-COMBINATION_SIZE:]


def estrategia_menos_frequentes(freq: Counter, _atrasos: dict[int, int]) -> list[int]:
    """As 6 dezenas que menos sairam ate aqui."""
    return _ranking_por_frequencia(freq)[:COMBINATION_SIZE]


def estrategia_mais_atrasadas(_freq: Counter, atrasos: dict[int, int]) -> list[int]:
    """As 6 dezenas com maior intervalo desde a ultima aparicao."""
    return sorted(atrasos, key=lambda dezena: atrasos[dezena], reverse=True)[
        :COMBINATION_SIZE
    ]


ESTRATEGIAS: dict[str, Estrategia] = {
    "mais_frequentes": estrategia_mais_frequentes,
    "menos_frequentes": estrategia_menos_frequentes,
    "mais_atrasadas": estrategia_mais_atrasadas,
}


def walk_forward(
    draws: Sequence[Draw], janela: int = JANELA_PADRAO
) -> dict[str, list[int]]:
    """Avalia cada estrategia nos ultimos ``janela`` sorteios, sem espiar o futuro.

    Para cada sorteio testado, a aposta e gerada apenas com os dados anteriores.

    Args:
        draws: Historico de sorteios em ordem cronologica.
        janela: Quantos sorteios finais usar como teste.

    Returns:
        Mapa estrategia -> lista de acertos (um valor por sorteio testado).
    """
    inicio = max(1, len(draws) - janela)
    freq: Counter = Counter()
    ultima_vez: dict[int, int] = {}
    acertos: dict[str, list[int]] = {nome: [] for nome in ESTRATEGIAS}

    for indice, sorteio in enumerate(draws):
        if indice >= inicio:
            atrasos = {
                dezena: indice - ultima_vez.get(dezena, -1)
                for dezena in range(MIN_NUMBER, MAX_NUMBER + 1)
            }
            sorteados = set(sorteio.dezenas)
            for nome, estrategia in ESTRATEGIAS.items():
                aposta = estrategia(freq, atrasos)
                acertos[nome].append(len(sorteados & set(aposta)))
        # Atualiza o estado DEPOIS de testar (walk-forward correto).
        for dezena in sorteio.dezenas:
            freq[dezena] += 1
            ultima_vez[dezena] = indice

    return acertos


def resumo_acertos(acertos: Sequence[int]) -> dict[str, float]:
    """Agrega uma lista de acertos em metricas (media e taxas por faixa)."""
    total = len(acertos)
    if total == 0:
        return {"apostas": 0, "media_acertos": 0.0, "pct_quadra": 0.0,
                "pct_quina": 0.0, "pct_sena": 0.0}
    return {
        "apostas": total,
        "media_acertos": sum(acertos) / total,
        "pct_quadra": 100 * sum(1 for h in acertos if h >= 4) / total,
        "pct_quina": 100 * sum(1 for h in acertos if h >= 5) / total,
        "pct_sena": 100 * sum(1 for h in acertos if h >= 6) / total,
    }


def probabilidade_exatos(acertos: int) -> float:
    """P(acertar exatamente ``acertos`` dezenas) numa aposta simples (hipergeometrica)."""
    return comb(COMBINATION_SIZE, acertos) * comb(
        MAX_NUMBER - COMBINATION_SIZE, COMBINATION_SIZE - acertos
    ) / TOTAL_COMBINACOES


def baseline_aleatorio() -> dict[str, float]:
    """Desempenho teorico exato de uma aposta aleatoria (o que se tem que bater)."""
    return {
        "apostas": float("inf"),
        "media_acertos": sum(m * probabilidade_exatos(m) for m in range(7)),
        "pct_quadra": 100 * sum(probabilidade_exatos(m) for m in (4, 5, 6)),
        "pct_quina": 100 * sum(probabilidade_exatos(m) for m in (5, 6)),
        "pct_sena": 100 * probabilidade_exatos(6),
    }


def evidencia_anti_divisao(draws: Sequence[Draw]) -> dict[str, float]:
    """Testa a premissa da anti-divisao com os ganhadores reais da sena.

    Premissa: combinacoes de aparencia 'popular' (score anti-divisao baixo) sao
    jogadas por mais gente, entao, quando saem, tendem a ter mais ganhadores.
    Usa apenas sorteios que tiveram ao menos um ganhador (``ganhadores_sena``).

    Returns:
        Medias de ganhadores para sorteios populares (score < mediana) e
        impopulares (score >= mediana), com o tamanho de cada grupo.
    """
    premiados = [d for d in draws if d.ganhadores_sena > 0]
    if len(premiados) < 2:
        return {"sorteios": len(premiados)}

    scores = sorted(score_anti_divisao(d.dezenas) for d in premiados)
    mediana = scores[len(scores) // 2]
    populares = [d for d in premiados if score_anti_divisao(d.dezenas) < mediana]
    impopulares = [d for d in premiados if score_anti_divisao(d.dezenas) >= mediana]
    if not populares or not impopulares:
        return {"sorteios": len(premiados)}

    return {
        "sorteios": len(premiados),
        "mediana_score": mediana,
        "populares_qtd": len(populares),
        "populares_media_ganhadores": mean(d.ganhadores_sena for d in populares),
        "impopulares_qtd": len(impopulares),
        "impopulares_media_ganhadores": mean(d.ganhadores_sena for d in impopulares),
    }


def _imprime_tabela(resultados: dict[str, dict[str, float]]) -> None:
    """Imprime a tabela comparativa de estrategias e baseline."""
    cabecalho = f"{'Estrategia':<20}{'media acertos':>14}{'% quadra+':>12}{'% quina+':>11}"
    print(cabecalho)
    print("-" * len(cabecalho))
    for nome, metricas in resultados.items():
        print(
            f"{nome:<20}{metricas['media_acertos']:>14.3f}"
            f"{metricas['pct_quadra']:>11.2f}%{metricas['pct_quina']:>10.2f}%"
        )


def _run(args: argparse.Namespace) -> None:
    """Handler da linha de comando."""
    draws = load_draws()
    if args.evidencia:
        dados = evidencia_anti_divisao(draws)
        print("Evidencia da anti-divisao (usa ganhadores reais da sena):")
        if "populares_media_ganhadores" not in dados:
            print(f"  dados insuficientes ({dados.get('sorteios', 0)} sorteios premiados).")
            return
        print(f"  sorteios premiados analisados: {int(dados['sorteios'])}")
        print(f"  populares (score < {dados['mediana_score']:.2f}): "
              f"{int(dados['populares_qtd'])} sorteios, "
              f"media {dados['populares_media_ganhadores']:.2f} ganhadores")
        print(f"  impopulares (score >= {dados['mediana_score']:.2f}): "
              f"{int(dados['impopulares_qtd'])} sorteios, "
              f"media {dados['impopulares_media_ganhadores']:.2f} ganhadores")
        diferenca = (dados["populares_media_ganhadores"]
                     - dados["impopulares_media_ganhadores"])
        veredito = "confirma" if diferenca > 0 else "nao confirma"
        print(f"  populares tem {diferenca:+.2f} ganhadores a mais -> {veredito} a premissa.")
        return

    acertos = walk_forward(draws, janela=args.janela)
    inicio = max(1, len(draws) - args.janela)
    print(f"Backtest walk-forward em {len(draws) - inicio} sorteios reais "
          f"(concursos {draws[inicio].concurso}-{draws[-1].concurso}).")
    print("Cada aposta usa so os dados anteriores ao sorteio.\n")
    resultados = {nome: resumo_acertos(hits) for nome, hits in acertos.items()}
    resultados["ALEATORIO (teorico)"] = baseline_aleatorio()
    _imprime_tabela(resultados)
    print("\nUma estrategia so 'funciona' se bater o aleatorio de forma consistente.")
    print("Backtest nao muda a probabilidade de ganhar. Jogue com responsabilidade.")


def _build_parser() -> argparse.ArgumentParser:
    """Monta o parser de linha de comando."""
    parser = argparse.ArgumentParser(
        description="Backtest walk-forward das estrategias da Mega-Sena."
    )
    parser.add_argument(
        "--janela", type=int, default=JANELA_PADRAO,
        help=f"Sorteios finais usados como teste (padrao {JANELA_PADRAO}).",
    )
    parser.add_argument(
        "--evidencia", action="store_true",
        help="Valida a premissa da anti-divisao com os ganhadores reais.",
    )
    parser.set_defaults(func=_run)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Ponto de entrada da linha de comando."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        args.func(args)
    except (ValueError, OSError) as erro:
        print(f"ERRO: {erro}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
