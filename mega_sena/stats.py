"""Estatísticas sobre o histórico de sorteios da Mega-Sena.

Todas as funções operam sobre listas de dezenas (``List[List[int]]``) ou
sobre listas de :class:`~mega_sena.data.Draw`, para que possam ser usadas tanto
com os dados empacotados quanto com combinações geradas.
"""

from __future__ import annotations

from collections import Counter
from typing import Dict, List, Sequence, Tuple

from mega_sena.data import MAX_NUMBER, MIN_NUMBER, Draw

ALL_NUMBERS = range(MIN_NUMBER, MAX_NUMBER + 1)


def frequency(draws: Sequence[Sequence[int]]) -> Counter:
    """Conta quantas vezes cada dezena foi sorteada."""
    counter: Counter = Counter()
    for draw in draws:
        counter.update(draw)
    return counter


def frequency_full(draws: Sequence[Sequence[int]]) -> Dict[int, int]:
    """Frequência de todas as dezenas (1-60), inclusive as que nunca saíram."""
    counts = frequency(draws)
    return {num: counts.get(num, 0) for num in ALL_NUMBERS}


def most_frequent(draws: Sequence[Sequence[int]], top: int = 6) -> List[Tuple[int, int]]:
    """Retorna as ``top`` dezenas mais sorteadas como pares (dezena, contagem)."""
    return frequency(draws).most_common(top)


def least_frequent(draws: Sequence[Sequence[int]], top: int = 6) -> List[Tuple[int, int]]:
    """Retorna as ``top`` dezenas menos sorteadas como pares (dezena, contagem)."""
    counts = frequency_full(draws)
    ordered = sorted(counts.items(), key=lambda item: (item[1], item[0]))
    return ordered[:top]


def overdue(draws: Sequence[Sequence[int]], top: int = 6) -> List[Tuple[int, int]]:
    """Dezenas mais atrasadas: as que há mais sorteios não aparecem.

    Args:
        draws: Sorteios em ordem cronológica (do mais antigo ao mais recente).
        top: Quantidade de dezenas a retornar.

    Returns:
        Pares (dezena, sorteios_de_atraso), do mais atrasado ao menos.
    """
    total = len(draws)
    last_seen: Dict[int, int] = {}
    for index, draw in enumerate(draws):
        for num in draw:
            last_seen[num] = index

    atraso = {
        num: total - 1 - last_seen[num] if num in last_seen else total
        for num in ALL_NUMBERS
    }
    ordered = sorted(atraso.items(), key=lambda item: (-item[1], item[0]))
    return ordered[:top]


def even_odd_ratio(draws: Sequence[Sequence[int]]) -> Dict[str, float]:
    """Proporção média de dezenas pares e ímpares por sorteio."""
    if not draws:
        return {"pares": 0.0, "impares": 0.0}
    total_even = sum(1 for draw in draws for num in draw if num % 2 == 0)
    total_numbers = sum(len(draw) for draw in draws)
    pares = total_even / total_numbers
    return {"pares": round(pares, 4), "impares": round(1 - pares, 4)}


def sum_distribution(draws: Sequence[Sequence[int]]) -> Dict[str, float]:
    """Estatísticas da soma das seis dezenas por sorteio."""
    sums = [sum(draw) for draw in draws]
    if not sums:
        return {"min": 0, "max": 0, "media": 0.0}
    return {
        "min": min(sums),
        "max": max(sums),
        "media": round(sum(sums) / len(sums), 2),
    }


# Faixa central de soma que concentra ~70% das combinações de 6 dezenas (média 183).
SOMA_CENTRAL_MIN = 150
SOMA_CENTRAL_MAX = 216


def parity_distribution(draws: Sequence[Sequence[int]]) -> Dict[str, int]:
    """Distribui os sorteios pelo padrão de paridade (pares/ímpares).

    Para cada sorteio conta quantas dezenas são pares e classifica o padrão como
    ``"3P/3I"``, ``"4P/2I"`` etc. Retorna um dicionário ordenado do padrão mais
    comum ao menos comum.
    """
    counter: Counter = Counter()
    for draw in draws:
        pares = sum(1 for num in draw if num % 2 == 0)
        impares = len(draw) - pares
        counter[f"{pares}P/{impares}I"] += 1
    return dict(counter.most_common())


def soma_central(dezenas: Sequence[int]) -> bool:
    """Indica se a soma das dezenas cai na faixa central (150 a 216).

    Filtrar por soma central não muda a chance individual, mas mantém os jogos
    de um lote representativos da massa central da distribuição.
    """
    return SOMA_CENTRAL_MIN <= sum(dezenas) <= SOMA_CENTRAL_MAX


def chi_square_uniformity(draws: Sequence[Sequence[int]]) -> Dict[str, float]:
    """Teste de aderência Qui-Quadrado para a uniformidade das dezenas.

    Compara a frequência observada de cada dezena com a esperada sob
    equiprobabilidade (E = 6 * T / 60). Um ``chi2`` acima do valor crítico
    (87.17 para gl=59, p<0.01) sugere desvio da aleatoriedade uniforme.

    Args:
        draws: Sorteios a auditar.

    Returns:
        Dicionário com ``chi2``, ``graus_liberdade``, ``esperado``,
        ``valor_critico`` (p<0.01) e ``significativo`` (bool).
    """
    total = len(draws)
    quantidade_dezenas = MAX_NUMBER - MIN_NUMBER + 1
    if total == 0:
        return {
            "chi2": 0.0,
            "graus_liberdade": quantidade_dezenas - 1,
            "esperado": 0.0,
            "valor_critico": 87.17,
            "significativo": False,
        }

    counts = frequency_full(draws)
    esperado = len(draws[0]) * total / quantidade_dezenas if draws[0] else 0.0
    chi2 = sum((counts[num] - esperado) ** 2 / esperado for num in ALL_NUMBERS)
    valor_critico = 87.17  # qui-quadrado, gl=59, p=0.01
    return {
        "chi2": round(chi2, 4),
        "graus_liberdade": quantidade_dezenas - 1,
        "esperado": round(esperado, 4),
        "valor_critico": valor_critico,
        "significativo": chi2 > valor_critico,
    }


def top_pairs(draws: Sequence[Sequence[int]], top: int = 10) -> List[Tuple[Tuple[int, int], int]]:
    """Pares de dezenas que mais saíram juntos."""
    from itertools import combinations

    counter: Counter = Counter()
    for draw in draws:
        for pair in combinations(sorted(draw), 2):
            counter[pair] += 1
    return counter.most_common(top)


def summary(draws: List[Draw]) -> Dict[str, object]:
    """Monta um resumo estatístico legível do histórico."""
    numbers = [draw.dezenas for draw in draws]
    acumulados = sum(1 for draw in draws if draw.acumulou)
    viradas = [draw for draw in draws if draw.is_virada]

    return {
        "total_concursos": len(draws),
        "primeiro_concurso": draws[0].concurso if draws else None,
        "ultimo_concurso": draws[-1].concurso if draws else None,
        "acumulados": acumulados,
        "taxa_acumulo": round(acumulados / len(draws), 4) if draws else 0.0,
        "total_viradas": len(viradas),
        "mais_frequentes": most_frequent(numbers, 10),
        "menos_frequentes": least_frequent(numbers, 10),
        "mais_atrasadas": overdue(numbers, 10),
        "pares_impares": even_odd_ratio(numbers),
        "distribuicao_paridade": parity_distribution(numbers),
        "soma": sum_distribution(numbers),
        "qui_quadrado": chi_square_uniformity(numbers),
    }
