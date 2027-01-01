"""Simulação de Monte Carlo e teste de colisão para a Mega-Sena.

Demonstra empiricamente que os sorteios são aleatórios e independentes:

- ``combo``: joga uma combinação em N sorteios simulados e compara os acertos
  observados com a probabilidade teórica (hipergeométrica).
- ``collisions``: teste reverso (birthday paradox), verifica se alguma
  combinação completa de 6 dezenas se repete em N sorteios.
- ``real``: checa se alguma combinação já repetiu no histórico real.

Nada aqui prevê números nem melhora a chance de ganhar, é estudo de
aleatoriedade. Jogue com responsabilidade.

Uso:
    python -m mega_sena.ml.simulate combo --numbers "9 10 22 39 53 57" --draws 9999
    python -m mega_sena.ml.simulate collisions --draws 9999 --trials 300
    python -m mega_sena.ml.simulate real
"""

from __future__ import annotations

import argparse
import random
import re
from collections import Counter
from math import comb, exp
from typing import Dict, List, Optional, Tuple

from mega_sena.data import COMBINATION_SIZE, MAX_NUMBER, MIN_NUMBER, load_draws

TOTAL_COMBINATIONS = comb(MAX_NUMBER, COMBINATION_SIZE)
_POOL = list(range(MIN_NUMBER, MAX_NUMBER + 1))


def parse_combo(text: str) -> List[int]:
    """Converte um texto com 6 dezenas em uma lista ordenada validada.

    Raises:
        ValueError: Se não houver exatamente 6 dezenas distintas em 1-60.
    """
    numbers = sorted({int(token) for token in re.findall(r"\d+", text)})
    if len(numbers) != COMBINATION_SIZE:
        raise ValueError(f"Informe exatamente {COMBINATION_SIZE} dezenas distintas")
    if numbers[0] < MIN_NUMBER or numbers[-1] > MAX_NUMBER:
        raise ValueError(f"As dezenas devem estar entre {MIN_NUMBER} e {MAX_NUMBER}")
    return numbers


def theoretical_counts(n_draws: int) -> Dict[int, float]:
    """Número esperado de sorteios com k acertos, para k de 0 a 6."""
    return {
        hits: n_draws
        * comb(COMBINATION_SIZE, hits)
        * comb(MAX_NUMBER - COMBINATION_SIZE, COMBINATION_SIZE - hits)
        / TOTAL_COMBINATIONS
        for hits in range(COMBINATION_SIZE + 1)
    }


def simulate_matches(
    combo: List[int], n_draws: int, seed: Optional[int] = None
) -> Counter:
    """Simula ``n_draws`` sorteios e conta os acertos da combinação dada.

    Returns:
        Counter mapeando número de acertos (0-6) para quantas vezes ocorreu.
    """
    rng = random.Random(seed)
    target = set(combo)
    counts: Counter = Counter()
    for _ in range(n_draws):
        draw = rng.sample(_POOL, COMBINATION_SIZE)
        counts[len(target.intersection(draw))] += 1
    return counts


def collision_probability(n_draws: int) -> float:
    """Probabilidade teórica de >= 1 combinação completa repetida (birthday)."""
    return 1 - exp(-n_draws * (n_draws - 1) / (2 * TOTAL_COMBINATIONS))


def find_repeats(n_draws: int, seed: Optional[int] = None) -> Dict[Tuple[int, ...], int]:
    """Simula ``n_draws`` sorteios e retorna as combinações completas repetidas."""
    rng = random.Random(seed)
    seen: Counter = Counter()
    for _ in range(n_draws):
        seen[tuple(sorted(rng.sample(_POOL, COMBINATION_SIZE)))] += 1
    return {combo: count for combo, count in seen.items() if count > 1}


def collision_experiment(
    n_draws: int, trials: int, seed: Optional[int] = None
) -> Tuple[int, int]:
    """Repete o teste de colisão ``trials`` vezes.

    Returns:
        Par (tandas com alguma repetição, total de combinações repetidas).
    """
    rng = random.Random(seed)
    trials_with_repeat = 0
    total_repeats = 0
    for _ in range(trials):
        seen: Counter = Counter()
        for _ in range(n_draws):
            seen[tuple(sorted(rng.sample(_POOL, COMBINATION_SIZE)))] += 1
        repeats = sum(1 for count in seen.values() if count > 1)
        if repeats:
            trials_with_repeat += 1
        total_repeats += repeats
    return trials_with_repeat, total_repeats


def real_duplicates() -> Tuple[Dict[Tuple[int, ...], int], int]:
    """Verifica repetições de combinações completas no histórico real.

    Returns:
        Par (combinações repetidas, total de concursos analisados).
    """
    draws = load_draws()
    counts = Counter(tuple(draw.dezenas) for draw in draws)
    repeats = {combo: count for combo, count in counts.items() if count > 1}
    return repeats, len(draws)


def _run_combo(args: argparse.Namespace) -> None:
    """Handler do subcomando ``combo``."""
    combo = parse_combo(args.numbers)
    observed = simulate_matches(combo, args.draws, args.seed)
    expected = theoretical_counts(args.draws)

    print(f"Combinacao: {' '.join(f'{n:02d}' for n in combo)}")
    print(f"Sorteios simulados: {args.draws} (seed={args.seed})")
    print(f"{'acertos':<8}{'observado':>12}{'esperado':>14}")
    for hits in range(COMBINATION_SIZE, -1, -1):
        print(f"{hits:<8}{observed.get(hits, 0):>12}{expected[hits]:>14.3f}")
    prizes = observed.get(4, 0) + observed.get(5, 0) + observed.get(6, 0)
    print(f"Premios (quadra+): {prizes} | sena: {observed.get(6, 0)}")


def _run_collisions(args: argparse.Namespace) -> None:
    """Handler do subcomando ``collisions``."""
    prob = collision_probability(args.draws)
    print(f"Espaco: {TOTAL_COMBINATIONS:,} combinacoes | sorteios por teste: {args.draws}")
    print(f"Prob. teorica de >=1 repeticao: {prob * 100:.1f}%")

    repeats = find_repeats(args.draws, args.seed)
    print(f"[teste unico seed={args.seed}] combinacoes repetidas: {len(repeats)}")
    for combo, count in repeats.items():
        print(f"   {' '.join(f'{n:02d}' for n in combo)} saiu {count}x")

    if args.trials > 1:
        with_repeat, total = collision_experiment(args.draws, args.trials, args.seed)
        pct = with_repeat / args.trials * 100
        print(f"[{args.trials} tandas] com repeticao: {with_repeat} ({pct:.1f}%) | "
              f"total de repetidas: {total}")


def _run_real(_: argparse.Namespace) -> None:
    """Handler do subcomando ``real``."""
    repeats, total = real_duplicates()
    print(f"Historico real: {total} concursos")
    print(f"Combinacoes completas que ja repetiram: {len(repeats)}")
    for combo, count in repeats.items():
        print(f"   {' '.join(f'{n:02d}' for n in combo)} ({count}x)")


def _build_parser() -> argparse.ArgumentParser:
    """Monta o parser de linha de comando."""
    parser = argparse.ArgumentParser(description="Simulacao de Monte Carlo da Mega-Sena.")
    sub = parser.add_subparsers(dest="mode", required=True)

    combo = sub.add_parser("combo", help="Joga uma combinacao em N sorteios simulados.")
    combo.add_argument("--numbers", required=True, help="As 6 dezenas, ex: '9 10 22 39 53 57'.")
    combo.add_argument("--draws", type=int, default=9999, help="Numero de sorteios (padrao 9999).")
    combo.add_argument("--seed", type=int, default=42, help="Semente aleatoria (padrao 42).")
    combo.set_defaults(func=_run_combo)

    collisions = sub.add_parser("collisions", help="Teste reverso de repeticao (birthday).")
    collisions.add_argument("--draws", type=int, default=9999, help="Sorteios por teste.")
    collisions.add_argument("--trials", type=int, default=1, help="Quantas tandas repetir.")
    collisions.add_argument("--seed", type=int, default=42, help="Semente aleatoria (padrao 42).")
    collisions.set_defaults(func=_run_collisions)

    real = sub.add_parser("real", help="Checa repeticoes no historico real.")
    real.set_defaults(func=_run_real)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """Ponto de entrada da linha de comando."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        args.func(args)
    except (ValueError, FileNotFoundError) as error:
        print(f"ERRO: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
