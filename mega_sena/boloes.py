"""Gera ``web/boloes.js`` a partir de um dump de bolões (JSON consolidado).

O dump vem da página de bolões das Loterias Caixa (recurso público de "bolão com
link" da lotérica). Este módulo apenas transforma um arquivo já baixado no
dataset enxuto que o dashboard consome, filtrando por modalidade. Nenhuma
raspagem é feita aqui.

Uso:
    python -m mega_sena.boloes caminho/do/bolao_dump_clean.json
    python -m mega_sena.boloes dump.json --modalidade QUINA
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

WEB_BOLOES_FILE = Path(__file__).resolve().parent.parent / "web" / "boloes.js"


def _bolao_resumo(bolao: dict) -> dict:
    """Extrai os campos relevantes de um bolão para o dashboard."""
    dezenas = sorted({int(num) for num in bolao.get("dezenas", [])})
    return {
        "preco": float(bolao.get("valor_cota_com_tarifa", 0) or 0),
        "cota_sem_tarifa": float(bolao.get("valor_cota_sem_tarifa", 0) or 0),
        "tarifa": float(bolao.get("tarifa_servico", 0) or 0),
        "cotas_total": int(bolao.get("cotas_total", 0) or 0),
        "cotas_disp": int(bolao.get("cotas_disponiveis", 0) or 0),
        "qtd_apostas": int(bolao.get("qtd_apostas", 0) or 0),
        "qtd_numeros": int(bolao.get("qtd_numeros", 0) or 0),
        "dezenas": dezenas,
    }


def build_web_boloes(
    dump_path: Path,
    modalidade: str = "MEGA_SENA",
    output: Optional[Path] = None,
) -> int:
    """Lê um dump de bolões e regrava ``web/boloes.js`` para a modalidade dada.

    Args:
        dump_path: Caminho do dump JSON consolidado.
        modalidade: Modalidade a filtrar (padrão ``MEGA_SENA``).
        output: Arquivo de saída. Padrão: ``web/boloes.js`` do projeto.

    Returns:
        A quantidade de bolões escritos.

    Raises:
        FileNotFoundError: Se o dump não existir.
        ValueError: Se não houver bolões da modalidade pedida.
    """
    if not dump_path.exists():
        raise FileNotFoundError(f"Dump não encontrado: {dump_path}")

    with dump_path.open(encoding="utf-8") as handle:
        dump = json.load(handle)

    selecionados = [
        bolao
        for bolao in dump.get("boloes", [])
        if str(bolao.get("modalidade", "")).upper() == modalidade.upper()
    ]
    if not selecionados:
        raise ValueError(f"Nenhum bolão da modalidade {modalidade} no dump")

    resumos = sorted(
        (_bolao_resumo(bolao) for bolao in selecionados),
        key=lambda item: item["preco"],
    )

    primeiro = selecionados[0]
    loterica = dump.get("loterica", {})
    payload = {
        "fonte": dump.get("fonte", ""),
        "capturado_em": dump.get("capturado_em", ""),
        "modalidade": modalidade.upper(),
        "loterica": {
            "codigo": loterica.get("codigo"),
            "nome_fantasia": loterica.get("nome_fantasia", ""),
            "endereco": loterica.get("endereco", ""),
            "codigo_formatado": loterica.get("codigo_formatado", ""),
        },
        "concurso": primeiro.get("concurso"),
        "data_sorteio": primeiro.get("data_sorteio", ""),
        "premio_estimado": float(primeiro.get("premio_estimado", 0) or 0),
        "boloes": resumos,
    }

    destino = output or WEB_BOLOES_FILE
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("w", encoding="utf-8") as handle:
        handle.write(
            "// Snapshot de boloes - fonte/data no proprio objeto. "
            "Gerado por mega_sena.boloes, nao editar manualmente.\n"
        )
        handle.write("window.MEGA_BOLOES = ")
        json.dump(payload, handle, ensure_ascii=False, separators=(",", ":"))
        handle.write(";\n")

    print(f"OK: {len(resumos)} bolões de {modalidade} salvos em {destino}")
    return len(resumos)


def main(argv: Optional[List[str]] = None) -> int:
    """Ponto de entrada da linha de comando."""
    parser = argparse.ArgumentParser(
        description="Gera web/boloes.js a partir de um dump de bolões."
    )
    parser.add_argument("dump", help="Caminho do dump JSON consolidado dos bolões.")
    parser.add_argument(
        "--modalidade",
        default="MEGA_SENA",
        help="Modalidade a filtrar (padrão: MEGA_SENA).",
    )
    args = parser.parse_args(argv)

    try:
        build_web_boloes(Path(args.dump), modalidade=args.modalidade)
    except (FileNotFoundError, ValueError, OSError, json.JSONDecodeError) as error:
        print(f"ERRO: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
