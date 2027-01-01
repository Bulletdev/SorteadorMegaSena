"""Desdobramentos (lottery wheels) com garantia via *covering design*.

Dado um conjunto (pool) de ``v`` dezenas escolhidas, gera o menor número
possível de jogos de 6 dezenas (busca gulosa, não necessariamente ótimo) tal
que **toda** combinação de ``t`` dezenas do pool apareça em pelo menos um jogo.

Garantia determinística (não é previsão, não aumenta a chance de ganhar):
    se ``t`` ou mais das dezenas sorteadas estiverem dentro do seu pool, pelo
    menos um dos jogos gerados terá no mínimo ``t`` acertos.

Assim, com ``t=4`` garante-se uma quadra, e com ``t=5`` uma quina, *condicionado*
a acertar ``t`` dezenas dentro do pool. É a mesma matemática dos fechamentos
vendidos em lotéricas, bem mais barata que o jogo múltiplo fechado.

Uso:
    python -m mega_sena.ml.wheels --pool "1 7 13 19 25 31 37 43 49 55" --garantia 4
"""

from __future__ import annotations

import argparse
import random
import re
from itertools import combinations
from math import comb
from typing import List, Optional, Sequence, Tuple

from mega_sena.data import COMBINATION_SIZE, MAX_NUMBER, MIN_NUMBER


def parse_pool(text: str) -> List[int]:
    """Converte um texto com dezenas num pool ordenado e validado.

    Raises:
        ValueError: Se houver menos de 7 dezenas distintas ou alguma fora de 1-60.
    """
    numeros = sorted({int(token) for token in re.findall(r"\d+", text)})
    if len(numeros) <= COMBINATION_SIZE:
        raise ValueError(
            f"O pool precisa de mais de {COMBINATION_SIZE} dezenas distintas"
        )
    if numeros[0] < MIN_NUMBER or numeros[-1] > MAX_NUMBER:
        raise ValueError(f"As dezenas devem estar entre {MIN_NUMBER} e {MAX_NUMBER}")
    return numeros


def covering_design(
    pool: Sequence[int],
    garantia: int = 4,
    k: int = COMBINATION_SIZE,
    seed: Optional[int] = None,
) -> List[List[int]]:
    """Gera jogos de ``k`` dezenas cobrindo toda ``garantia``-combinação do pool.

    Busca gulosa (*greedy set cover*): a cada passo escolhe o jogo que cobre o
    maior número de combinações ainda descobertas.

    Args:
        pool: Dezenas escolhidas (``v`` > ``k``).
        garantia: Tamanho ``t`` da garantia (ex.: 4 = quadra, 5 = quina).
        k: Dezenas por jogo (padrão 6).
        seed: Semente para desempate reproduzível.

    Returns:
        Lista de jogos (listas ordenadas de dezenas) com a garantia pedida.

    Raises:
        ValueError: Se os parâmetros forem incoerentes (ex.: ``garantia`` > ``k``).
    """
    dezenas = sorted(set(pool))
    if len(dezenas) <= k:
        raise ValueError(f"O pool precisa de mais de {k} dezenas distintas")
    if not 1 <= garantia <= k:
        raise ValueError(f"A garantia deve estar entre 1 e {k}")
    if garantia > len(dezenas):
        raise ValueError("A garantia não pode exceder o tamanho do pool")

    # Pré-computa, para cada jogo candidato, as combinações-alvo que ele cobre.
    candidatos: List[Tuple[Tuple[int, ...], frozenset]] = [
        (jogo, frozenset(combinations(jogo, garantia)))
        for jogo in combinations(dezenas, k)
    ]
    rng = random.Random(seed)
    rng.shuffle(candidatos)

    escolhidos: List[List[int]] = []
    descobertos = set(combinations(dezenas, garantia))
    while descobertos:
        melhor_jogo: Optional[Tuple[int, ...]] = None
        melhor_cobre: frozenset = frozenset()
        melhor_cobertura = 0
        for jogo, cobre in candidatos:
            ganho = len(cobre & descobertos)
            if ganho > melhor_cobertura:
                melhor_cobertura = ganho
                melhor_jogo = jogo
                melhor_cobre = cobre
        if melhor_jogo is None:  # salvaguarda, não deve ocorrer
            break
        escolhidos.append(list(melhor_jogo))
        descobertos -= melhor_cobre
    return sorted(escolhidos)


def verifica_garantia(
    tickets: Sequence[Sequence[int]], pool: Sequence[int], garantia: int
) -> bool:
    """Confirma que todo subconjunto de ``garantia`` dezenas do pool é coberto.

    Retorna ``True`` se, para cada ``garantia``-combinação do pool, existe um
    jogo que a contém inteira.
    """
    jogos = [set(t) for t in tickets]
    for alvo in combinations(sorted(set(pool)), garantia):
        alvo_set = set(alvo)
        if not any(alvo_set <= jogo for jogo in jogos):
            return False
    return True


def melhor_acerto(tickets: Sequence[Sequence[int]], sorteio: Sequence[int]) -> int:
    """Maior número de acertos entre os jogos, dado um sorteio de 6 dezenas."""
    sorteados = set(sorteio)
    if not tickets:
        return 0
    return max(len(sorteados & set(jogo)) for jogo in tickets)


def custo_multiplo_fechado(v: int, k: int = COMBINATION_SIZE) -> int:
    """Quantos jogos de ``k`` dezenas equivalem a um jogo múltiplo de ``v`` dezenas."""
    return comb(v, k)


def _run(args: argparse.Namespace) -> None:
    """Handler da linha de comando."""
    pool = parse_pool(args.pool)
    jogos = covering_design(pool, garantia=args.garantia, seed=args.seed)
    fechado = custo_multiplo_fechado(len(pool))
    economia = 100 * (1 - len(jogos) / fechado) if fechado else 0.0

    print(f"Pool ({len(pool)} dezenas): {' '.join(f'{n:02d}' for n in pool)}")
    print(
        f"Garantia: se {args.garantia}+ dezenas sorteadas cairem no pool, "
        f"ao menos 1 jogo acerta {args.garantia}+."
    )
    print(
        f"Jogos no desdobramento: {len(jogos)} "
        f"(jogo multiplo fechado precisaria de {fechado}, economia de {economia:.0f}%)"
    )
    for i, jogo in enumerate(jogos, 1):
        print(f"  {i:>3}. {' '.join(f'{n:02d}' for n in jogo)}")
    ok = verifica_garantia(jogos, pool, args.garantia)
    print(f"Garantia verificada: {'OK' if ok else 'FALHOU'}")
    print("Desdobramento nao aumenta a chance de ganhar. Jogue com responsabilidade.")


def _build_parser() -> argparse.ArgumentParser:
    """Monta o parser de linha de comando."""
    parser = argparse.ArgumentParser(
        description="Desdobramento com garantia (covering design) para a Mega-Sena."
    )
    parser.add_argument(
        "--pool", required=True, help="Dezenas do pool, ex: '1 7 13 19 25 31 37'."
    )
    parser.add_argument(
        "--garantia",
        type=int,
        default=4,
        help="Tamanho da garantia: 4 (quadra) ou 5 (quina). Padrao 4.",
    )
    parser.add_argument(
        "--seed", type=int, default=42, help="Semente para desempate (padrao 42)."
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
