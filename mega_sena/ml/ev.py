"""Valor esperado (EV) com divisão de prêmio e índice de acúmulo (timing).

Nenhuma destas contas muda a probabilidade de acertar. O que elas modelam é o
*quanto se leva se ganhar* e *quando a aposta deixa de ser matematicamente
desfavorável*:

- ``valor_esperado``: EV líquido de um bilhete considerando que o prêmio da sena
  é dividido com outros ganhadores (modelo de Poisson sobre o número de apostas).
- ``ponto_equilibrio``: prêmio mínimo da sena para o EV (antes de impostos e
  divisão) deixar de ser negativo.
- ``indice_acumulo``: razão entre o prêmio acumulado e o ponto de equilíbrio.

Uso:
    python -m mega_sena.ml.ev --premio 200000000 --custo 6 --apostas 100000000
"""

from __future__ import annotations

import argparse
from math import comb, exp
from typing import Dict, List, Optional

from mega_sena.core import probabilidade_acerto
from mega_sena.data import COMBINATION_SIZE, MAX_NUMBER

TOTAL_COMBINACOES = comb(MAX_NUMBER, COMBINATION_SIZE)
CUSTO_PADRAO = 6.0  # R$ por aposta simples (Mega-Sena a partir de 2024)


def ponto_equilibrio(custo: float = CUSTO_PADRAO) -> float:
    """Prêmio da sena que zera o EV bruto de uma aposta simples (sem divisão).

    É ``custo * C(60, 6)``: abaixo disso, mesmo sem dividir, a aposta tem EV
    negativo apenas pela faixa principal.
    """
    return custo * TOTAL_COMBINACOES


def indice_acumulo(premio_sena: float, custo: float = CUSTO_PADRAO) -> float:
    """Razão entre o prêmio acumulado e o ponto de equilíbrio.

    Valores acima de 1.0 indicam que o prêmio da sena, sozinho, já supera o
    ponto de equilíbrio teórico (ainda ignorando quinas, quadras e divisão).
    """
    equilibrio = ponto_equilibrio(custo)
    return premio_sena / equilibrio if equilibrio else 0.0


def ganhadores_esperados(probabilidade: float, apostas: int) -> float:
    """Número esperado de outros bilhetes premiados na mesma faixa (taxa de Poisson)."""
    return max(0.0, probabilidade * apostas)


def premio_medio_dividido(premio: float, outros_ganhadores_esperados: float) -> float:
    """Prêmio médio recebido dividindo com ``E[outros ganhadores]`` apostadores.

    Usa o fator ``(1 - e^-λ) / λ`` (valor esperado de ``1/(1+K)`` para ``K`` de
    Poisson, já contando que você é um dos ganhadores), convergindo para o
    prêmio cheio quando ``λ -> 0``.
    """
    lam = outros_ganhadores_esperados
    if lam <= 0:
        return premio
    return premio * (1 - exp(-lam)) / lam


def valor_esperado(
    premios: Dict[int, float],
    apostas: int,
    custo: float = CUSTO_PADRAO,
    k: int = COMBINATION_SIZE,
) -> Dict[str, float]:
    """EV líquido de um bilhete, somando as faixas e descontando a divisão.

    Args:
        premios: Prêmio total de cada faixa, mapeando acertos (4, 5, 6) -> valor.
        apostas: Número de apostas simples concorrentes no concurso.
        custo: Custo da aposta.
        k: Dezenas marcadas (6 a 20).

    Returns:
        Dicionário com o EV de cada faixa, o ``ev`` total líquido e o
        ``retorno`` (EV total / custo).
    """
    detalhe: Dict[str, float] = {}
    bruto = 0.0
    for acertos, bolo in premios.items():
        prob = probabilidade_acerto(k, acertos)
        outros = ganhadores_esperados(prob, apostas)
        recebido = premio_medio_dividido(bolo, outros)
        contribuicao = prob * recebido
        detalhe[f"ev_{acertos}"] = round(contribuicao, 4)
        bruto += contribuicao
    ev = bruto - custo
    return {
        **detalhe,
        "ev_bruto": round(bruto, 4),
        "custo": custo,
        "ev": round(ev, 4),
        "retorno": round(bruto / custo, 4) if custo else 0.0,
    }


def _run(args: argparse.Namespace) -> None:
    """Handler da linha de comando."""
    equilibrio = ponto_equilibrio(args.custo)
    indice = indice_acumulo(args.premio, args.custo)
    print(f"Espaco amostral: {TOTAL_COMBINACOES:,} combinacoes")
    print(f"Ponto de equilibrio (sena): R$ {equilibrio:,.2f}")
    print(f"Premio acumulado da sena:   R$ {args.premio:,.2f}")
    print(f"Indice de acumulo: {indice:.3f} ({'favoravel' if indice >= 1 else 'desfavoravel'})")

    premios = {6: args.premio}
    if args.quina:
        premios[5] = args.quina
    if args.quadra:
        premios[4] = args.quadra
    resultado = valor_esperado(premios, args.apostas, args.custo)
    print(
        f"EV liquido (apostas={args.apostas:,}, custo=R${args.custo:.2f}): "
        f"R$ {resultado['ev']:,.4f} | retorno bruto {resultado['retorno']:.3f}x"
    )
    print("EV nao muda a chance de ganhar; so informa timing. Jogue com responsabilidade.")


def _build_parser() -> argparse.ArgumentParser:
    """Monta o parser de linha de comando."""
    parser = argparse.ArgumentParser(
        description="Valor esperado e indice de acumulo da Mega-Sena."
    )
    parser.add_argument(
        "--premio", type=float, required=True, help="Premio acumulado da sena (R$)."
    )
    parser.add_argument(
        "--custo", type=float, default=CUSTO_PADRAO, help="Custo da aposta (padrao 6)."
    )
    parser.add_argument(
        "--apostas", type=int, default=0, help="Apostas concorrentes no concurso."
    )
    parser.add_argument(
        "--quina", type=float, default=0.0, help="Bolo total da faixa quina (R$)."
    )
    parser.add_argument(
        "--quadra", type=float, default=0.0, help="Bolo total da faixa quadra (R$)."
    )
    parser.set_defaults(func=_run)
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """Ponto de entrada da linha de comando."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        args.func(args)
    except ValueError as error:
        print(f"ERRO: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
