"""Carregamento e modelagem dos dados históricos da Mega-Sena.

Os sorteios ficam empacotados em ``data/megasena_all.json`` (histórico completo)
e ``data/mega_da_virada.json`` (sorteios de virada), no mesmo formato da API
pública de loterias da Caixa, veja :mod:`mega_sena.updater`.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import List, Optional

# Diretório data/ na raiz do projeto (um nível acima do pacote).
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ALL_DRAWS_FILE = DATA_DIR / "megasena_all.json"
VIRADA_FILE = DATA_DIR / "mega_da_virada.json"

MIN_NUMBER = 1
MAX_NUMBER = 60
COMBINATION_SIZE = 6


@dataclass(frozen=True)
class Draw:
    """Um sorteio da Mega-Sena já normalizado."""

    concurso: int
    data: Optional[date]
    dezenas: List[int]
    acumulou: bool = False
    ganhadores_sena: int = 0
    premio_sena: float = 0.0
    ano: Optional[int] = field(default=None)

    @property
    def is_virada(self) -> bool:
        """Indica se o sorteio é da Mega da Virada (31/12 ou 01/01)."""
        if self.data is None:
            return False
        dia_mes = (self.data.day, self.data.month)
        return dia_mes in ((31, 12), (1, 1))


def _parse_date(value: str) -> Optional[date]:
    """Converte uma data no formato ``dd/mm/aaaa`` para :class:`date`."""
    try:
        dia, mes, ano = (int(part) for part in value.split("/"))
    except (ValueError, AttributeError):
        return None
    try:
        return date(ano, mes, dia)
    except ValueError:
        return None


def _sena_prize(premiacoes: List[dict]) -> tuple[int, float]:
    """Extrai ganhadores e valor da faixa de 6 acertos (sena)."""
    for premio in premiacoes:
        faixa = premio.get("faixa")
        descricao = str(premio.get("descricao", "")).lower()
        if faixa == 1 or descricao.startswith("6"):
            ganhadores = int(premio.get("ganhadores", 0) or 0)
            valor = float(premio.get("valorPremio", 0) or 0.0)
            return ganhadores, valor
    return 0, 0.0


def _draw_from_record(record: dict) -> Optional[Draw]:
    """Normaliza um registro cru da API/arquivo para um :class:`Draw`."""
    dezenas_raw = record.get("dezenas") or []
    try:
        dezenas = sorted(int(d) for d in dezenas_raw)
    except (TypeError, ValueError):
        return None
    if len(dezenas) != COMBINATION_SIZE:
        return None

    data_sorteio = _parse_date(record.get("data", ""))
    ganhadores, premio = _sena_prize(record.get("premiacoes", []))

    return Draw(
        concurso=int(record.get("concurso", 0)),
        data=data_sorteio,
        dezenas=dezenas,
        acumulou=bool(record.get("acumulou", False)),
        ganhadores_sena=ganhadores,
        premio_sena=premio,
        ano=data_sorteio.year if data_sorteio else None,
    )


def load_draws(path: Optional[Path] = None) -> List[Draw]:
    """Carrega os sorteios de um arquivo JSON e devolve ordenado por concurso.

    Args:
        path: Caminho do arquivo. Padrão: histórico completo empacotado.

    Returns:
        Lista de :class:`Draw` válidos, ordenada por número do concurso.

    Raises:
        FileNotFoundError: Se o arquivo de dados não existir.
    """
    source = path or ALL_DRAWS_FILE
    if not source.exists():
        raise FileNotFoundError(
            f"Arquivo de dados não encontrado: {source}. "
            "Rode 'python -m mega_sena.updater' para baixar o histórico."
        )

    with source.open(encoding="utf-8") as handle:
        records = json.load(handle)

    draws = [draw for record in records if (draw := _draw_from_record(record))]
    draws.sort(key=lambda item: item.concurso)
    return draws


def load_virada_draws(path: Optional[Path] = None) -> List[Draw]:
    """Carrega apenas os sorteios da Mega da Virada empacotados."""
    return load_draws(path or VIRADA_FILE)


def draw_numbers(draws: List[Draw]) -> List[List[int]]:
    """Extrai apenas as listas de dezenas de uma lista de sorteios."""
    return [draw.dezenas for draw in draws]
