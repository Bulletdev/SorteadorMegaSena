"""Atualizador do histórico de sorteios a partir da API pública de loterias.

Usa a API comunitária ``loteriascaixa-api`` (mesmo formato dos arquivos
empacotados). Baixa o histórico completo e regrava ``data/megasena_all.json``,
além de recortar os sorteios da Mega da Virada em ``data/mega_da_virada.json``.

Uso:
    python -m mega_sena.updater            # atualiza tudo
    python -m mega_sena.updater --latest   # mostra apenas o último concurso
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import List

from mega_sena.data import ALL_DRAWS_FILE, VIRADA_FILE, load_draws

API_BASE = "https://loteriascaixa-api.herokuapp.com/api/megasena"
WEB_DATA_FILE = ALL_DRAWS_FILE.parent.parent / "web" / "data.js"
TIMEOUT_SECONDS = 60
USER_AGENT = "SorteadorMegaSena/2.0 (+https://github.com/Bulletdev/SorteadorMegaSena)"


def _fetch_json(url: str) -> object:
    """Busca e decodifica um recurso JSON da API."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310
        return json.loads(response.read().decode("utf-8"))


def _is_virada(record: dict) -> bool:
    """Indica se o registro é um sorteio da Mega da Virada (31/12 ou 01/01)."""
    data = str(record.get("data", ""))
    return data.startswith("31/12") or data.startswith("01/01")


def _save_json(records: object, path: Path) -> None:
    """Grava os registros em disco com indentação legível."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(records, handle, ensure_ascii=False, indent=2)


def rebuild_web_data() -> None:
    """Regera ``web/data.js`` (dataset compacto) a partir dos dados salvos."""
    if not WEB_DATA_FILE.parent.exists():
        return
    draws = load_draws()
    compact = [
        {
            "c": draw.concurso,
            "d": draw.data.strftime("%d/%m/%Y") if draw.data else "",
            "n": draw.dezenas,
            "a": draw.acumulou,
        }
        for draw in draws
    ]
    with WEB_DATA_FILE.open("w", encoding="utf-8") as handle:
        handle.write("// Gerado a partir de data/megasena_all.json - nao editar manualmente\n")
        handle.write("window.MEGA_DRAWS = ")
        json.dump(compact, handle, ensure_ascii=False, separators=(",", ":"))
        handle.write(";\n")
    print(f"OK: dataset do dashboard regerado em {WEB_DATA_FILE}")


def update_all() -> int:
    """Baixa o histórico completo e regrava os arquivos de dados.

    Returns:
        O número do último concurso baixado.

    Raises:
        urllib.error.URLError: Se a API não puder ser acessada.
    """
    print(f"Baixando histórico completo de {API_BASE} ...")
    records = _fetch_json(API_BASE)
    if not isinstance(records, list) or not records:
        raise ValueError("Resposta inesperada da API: lista vazia")

    records.sort(key=lambda item: int(item.get("concurso", 0)))
    _save_json(records, ALL_DRAWS_FILE)

    viradas: List[dict] = [rec for rec in records if _is_virada(rec)]
    _save_json(viradas, VIRADA_FILE)

    rebuild_web_data()

    ultimo = int(records[-1].get("concurso", 0))
    print(f"OK: {len(records)} concursos salvos em {ALL_DRAWS_FILE}")
    print(f"OK: {len(viradas)} sorteios de virada salvos em {VIRADA_FILE}")
    print(f"Último concurso: {ultimo}")
    return ultimo


def show_latest() -> None:
    """Mostra o último concurso disponível na API, sem gravar nada."""
    record = _fetch_json(f"{API_BASE}/latest")
    if isinstance(record, dict):
        print(f"Concurso {record.get('concurso')} - {record.get('data')}")
        print(f"Dezenas: {record.get('dezenas')}")


def main(argv: List[str] | None = None) -> int:
    """Ponto de entrada da linha de comando do atualizador."""
    parser = argparse.ArgumentParser(description="Atualiza o histórico da Mega-Sena.")
    parser.add_argument(
        "--latest",
        action="store_true",
        help="Mostra apenas o último concurso, sem baixar o histórico.",
    )
    args = parser.parse_args(argv)

    try:
        if args.latest:
            show_latest()
        else:
            update_all()
    except (urllib.error.URLError, ValueError, OSError) as error:
        print(f"ERRO ao atualizar: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
