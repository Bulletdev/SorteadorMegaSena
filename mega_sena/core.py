"""Geração e análise de combinações da Mega-Sena.

A classe :class:`SorteadorMegaSena` gera combinações usando o histórico real de
sorteios. Quando nenhum dado é passado, carrega o histórico completo empacotado.
"""

from __future__ import annotations

import math
import random
from typing import Dict, List, Optional, Sequence

from mega_sena import stats
from mega_sena.data import (
    COMBINATION_SIZE,
    MAX_NUMBER,
    MIN_NUMBER,
    Draw,
    draw_numbers,
    load_draws,
)

METHODS = ("most_frequent", "least_frequent", "mixed", "random", "weighted", "overdue")


def combinacoes_possiveis(n: int = MAX_NUMBER, k: int = COMBINATION_SIZE) -> int:
    """Número de combinações possíveis de ``k`` dezenas dentre ``n`` (espaço amostral).

    Para os valores padrão (60 dezenas, 6 marcadas) retorna 50.063.860.
    """
    return math.comb(n, k)


def probabilidade_acerto(k: int, acertos: int) -> float:
    """Probabilidade de acertar exatamente ``acertos`` dezenas numa aposta de ``k``.

    Segue a distribuição hipergeométrica para a Mega-Sena (6 sorteadas em 60):

        P(X = m) = C(6, m) * C(54, k - m) / C(60, k)

    Args:
        k: Quantidade de dezenas marcadas no bilhete (6 a 20).
        acertos: Quantidade de acertos a avaliar (0 a 6).

    Returns:
        A probabilidade, entre 0.0 e 1.0.

    Raises:
        ValueError: Se ``k`` ou ``acertos`` estiverem fora dos limites da Mega-Sena.
    """
    dentro_dos_limites = 0 <= acertos <= COMBINATION_SIZE <= k <= 20
    if not dentro_dos_limites:
        raise ValueError("Parâmetros fora dos limites da Mega-Sena.")
    favoraveis = math.comb(COMBINATION_SIZE, acertos) * math.comb(
        MAX_NUMBER - COMBINATION_SIZE, k - acertos
    )
    return favoraveis / math.comb(MAX_NUMBER, k)


def score_anti_divisao(dezenas: Sequence[int]) -> float:
    """Estima quão impopular é um jogo, de 0.0 a 1.0 (maior = divide menos o prêmio).

    Não altera a chance de ganhar: pondera vieses humanos conhecidos (datas,
    sequências, progressões, múltiplos de 5) que concentram apostas idênticas.
    Quanto maior o score, menor o número esperado de co-ganhadores caso você vença.
    """
    ordenadas = sorted(dezenas)
    score = 1.0

    # 1. Penaliza excesso de números de calendário (1 a 31), tipicos de datas.
    calendario = sum(1 for d in ordenadas if d <= 31)
    if calendario >= 5:
        score -= 0.45
    elif calendario == 4:
        score -= 0.25

    # 2. Penaliza dezenas consecutivas (ex: 10-11-12).
    consecutivos = sum(
        1 for i in range(len(ordenadas) - 1) if ordenadas[i + 1] - ordenadas[i] == 1
    )
    score -= consecutivos * 0.15

    # 3. Penaliza progressão aritmética constante (ex: 5-10-15-20-25-30).
    diffs = {ordenadas[i + 1] - ordenadas[i] for i in range(len(ordenadas) - 1)}
    if len(ordenadas) >= 3 and len(diffs) == 1:
        score -= 0.50

    # 4. Penaliza excesso de múltiplos de 5 (coluna "redonda" do volante).
    mult_5 = sum(1 for d in ordenadas if d % 5 == 0)
    if mult_5 >= 4:
        score -= 0.30

    return max(0.0, round(score, 3))


class SorteadorMegaSena:
    """Gera e analisa combinações de números da Mega-Sena.

    Oferece estratégias baseadas no histórico real: números mais/menos
    frequentes, atrasados, sorteio ponderado pela frequência, misto e aleatório.
    """

    MIN_NUMBER = MIN_NUMBER
    MAX_NUMBER = MAX_NUMBER
    COMBINATION_SIZE = COMBINATION_SIZE

    def __init__(self, historical_results: Optional[Sequence[Sequence[int]]] = None):
        """Inicializa o gerador com resultados históricos.

        Args:
            historical_results: Lista de sorteios (cada um com 6 dezenas). Se
                ``None``, carrega o histórico completo empacotado do projeto.
        """
        if historical_results is None:
            draws: List[Draw] = load_draws()
            historical_results = draw_numbers(draws)

        self._validate_historical_results(historical_results)
        self.historical_results = [list(draw) for draw in historical_results]

        counts = stats.frequency(self.historical_results)
        pool_size = max(COMBINATION_SIZE, 20)

        self.most_frequent_numbers = [num for num, _ in counts.most_common(pool_size)]
        self.least_frequent_numbers = [
            num for num, _ in stats.least_frequent(self.historical_results, pool_size)
        ]
        self.overdue_numbers = [
            num for num, _ in stats.overdue(self.historical_results, pool_size)
        ]
        self.all_numbers = list(range(MIN_NUMBER, MAX_NUMBER + 1))

        self._weights = [counts.get(num, 0) + 1 for num in self.all_numbers]

    def _validate_historical_results(self, results: Sequence[Sequence[int]]) -> None:
        """Valida que cada sorteio tem 6 dezenas únicas no intervalo 1-60."""
        if not results:
            raise ValueError("É preciso ao menos um sorteio histórico")

        for draw in results:
            if len(draw) != COMBINATION_SIZE:
                raise ValueError(
                    f"Cada sorteio deve ter exatamente {COMBINATION_SIZE} dezenas"
                )
            if any(num < MIN_NUMBER or num > MAX_NUMBER for num in draw):
                raise ValueError(
                    f"As dezenas devem estar entre {MIN_NUMBER} e {MAX_NUMBER}"
                )
            if len(set(draw)) != len(draw):
                raise ValueError("Não são permitidas dezenas repetidas num sorteio")

    def generate_combinations(
        self,
        method: str = "mixed",
        num_combinations: int = 5,
    ) -> List[List[int]]:
        """Gera combinações de dezenas usando a estratégia escolhida.

        Args:
            method: Uma de :data:`METHODS`.
            num_combinations: Quantidade de combinações a gerar (>= 1).

        Returns:
            Lista de combinações, cada uma com 6 dezenas ordenadas.

        Raises:
            ValueError: Se o método for inválido ou a quantidade for menor que 1.
        """
        if num_combinations < 1:
            raise ValueError("O número de combinações deve ser ao menos 1")

        generators = {
            "most_frequent": self._generate_most_frequent,
            "least_frequent": self._generate_least_frequent,
            "mixed": self._generate_mixed,
            "random": self._generate_random,
            "weighted": self._generate_weighted,
            "overdue": self._generate_overdue,
        }

        generator = generators.get(method)
        if generator is None:
            raise ValueError(f"Método inválido. Escolha entre {list(generators.keys())}")

        return [sorted(generator()) for _ in range(num_combinations)]

    def _generate_most_frequent(self) -> List[int]:
        """Combinação sorteada entre as dezenas mais frequentes."""
        return random.sample(self.most_frequent_numbers, COMBINATION_SIZE)

    def _generate_least_frequent(self) -> List[int]:
        """Combinação sorteada entre as dezenas menos frequentes."""
        return random.sample(self.least_frequent_numbers, COMBINATION_SIZE)

    def _generate_overdue(self) -> List[int]:
        """Combinação sorteada entre as dezenas mais atrasadas."""
        return random.sample(self.overdue_numbers, COMBINATION_SIZE)

    def _generate_mixed(self) -> List[int]:
        """Metade das dezenas mais frequentes, metade das menos frequentes."""
        metade = COMBINATION_SIZE // 2
        combination = random.sample(self.most_frequent_numbers, metade) + random.sample(
            self.least_frequent_numbers, COMBINATION_SIZE - metade
        )
        # Garante 6 dezenas distintas mesmo se houver sobreposição entre os pools.
        unique = list(dict.fromkeys(combination))
        while len(unique) < COMBINATION_SIZE:
            candidate = random.choice(self.all_numbers)
            if candidate not in unique:
                unique.append(candidate)
        return unique[:COMBINATION_SIZE]

    def _generate_random(self) -> List[int]:
        """Combinação totalmente aleatória entre 1 e 60."""
        return random.sample(self.all_numbers, COMBINATION_SIZE)

    def _generate_weighted(self) -> List[int]:
        """Combinação aleatória ponderada pela frequência histórica."""
        chosen: List[int] = []
        pool = list(self.all_numbers)
        weights = list(self._weights)
        for _ in range(COMBINATION_SIZE):
            pick = random.choices(range(len(pool)), weights=weights, k=1)[0]
            chosen.append(pool.pop(pick))
            weights.pop(pick)
        return chosen

    def gerar_anti_divisao(
        self, num_combinations: int = 5, oversample: int = 200
    ) -> List[List[int]]:
        """Gera combinações aleatórias e devolve as de maior score anti-divisão.

        Sorteia ``oversample`` candidatos aleatórios distintos e retorna as
        ``num_combinations`` com maior :func:`score_anti_divisao`. Não aumenta a
        chance de ganhar, apenas evita padrões humanos para reduzir rateio.

        Args:
            num_combinations: Quantas combinações retornar (>= 1).
            oversample: Quantos candidatos gerar antes de ranquear (>= num_combinations).

        Returns:
            Lista de combinações ordenadas, da mais impopular para a menos.

        Raises:
            ValueError: Se ``num_combinations`` for menor que 1.
        """
        if num_combinations < 1:
            raise ValueError("O número de combinações deve ser ao menos 1")

        total = max(oversample, num_combinations)
        candidatos: dict[tuple, list[int]] = {}
        # Gera candidatos distintos; o limite de tentativas evita laço infinito.
        for _ in range(total * 5):
            combo = sorted(random.sample(self.all_numbers, COMBINATION_SIZE))  # nosec B311
            candidatos[tuple(combo)] = combo
            if len(candidatos) >= total:
                break

        ranqueados = sorted(
            candidatos.values(), key=score_anti_divisao, reverse=True
        )
        return ranqueados[:num_combinations]

    def analyze_combinations(self, combinations: List[List[int]]) -> Dict[str, object]:
        """Analisa um conjunto de combinações geradas.

        Args:
            combinations: Lista de combinações a analisar.

        Returns:
            Dicionário com total, combinações únicas e frequência das dezenas.
        """
        if not combinations:
            return {
                "total_combinations": 0,
                "unique_combinations": 0,
                "frequency_analysis": {},
            }

        counts = stats.frequency(combinations)
        return {
            "total_combinations": len(combinations),
            "unique_combinations": len({tuple(combo) for combo in combinations}),
            "frequency_analysis": dict(counts),
        }
