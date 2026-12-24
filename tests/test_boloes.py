"""Testes do gerador de dados de bolões para o dashboard."""

import json
from pathlib import Path

import pytest

from mega_sena.boloes import build_web_boloes

DUMP = {
    "fonte": "https://exemplo/bolao",
    "capturado_em": "2026-12-24T09:48:03.862",
    "loterica": {"codigo": 19480, "nome_fantasia": "LOTERICA TESTE", "endereco": "RUA X"},
    "boloes": [
        {
            "modalidade": "MEGA_SENA",
            "concurso": 3100,
            "data_sorteio": "01/01/2027",
            "premio_estimado": 1_000_000_000.0,
            "valor_cota_com_tarifa": 40.5,
            "valor_cota_sem_tarifa": 35.0,
            "tarifa_servico": 5.5,
            "cotas_total": 14,
            "cotas_disponiveis": 7,
            "qtd_apostas": 10,
            "qtd_numeros": 7,
            "dezenas": [10, 5, 5, 20, 33, 44],
        },
        {
            "modalidade": "MEGA_SENA",
            "concurso": 3100,
            "data_sorteio": "01/01/2027",
            "premio_estimado": 1_000_000_000.0,
            "valor_cota_com_tarifa": 20.25,
            "valor_cota_sem_tarifa": 15.0,
            "tarifa_servico": 5.25,
            "cotas_total": 14,
            "cotas_disponiveis": 11,
            "qtd_apostas": 5,
            "qtd_numeros": 7,
            "dezenas": [1, 2, 3, 4, 5, 6],
        },
        {"modalidade": "QUINA", "dezenas": [1, 2, 3, 4, 5]},
    ],
}


@pytest.fixture
def dump_file(tmp_path: Path) -> Path:
    path = tmp_path / "dump.json"
    path.write_text(json.dumps(DUMP), encoding="utf-8")
    return path


def _load_payload(js_path: Path) -> dict:
    text = js_path.read_text(encoding="utf-8")
    start = text.index("{")
    end = text.rindex("}") + 1
    return json.loads(text[start:end])


def test_build_filters_and_sorts(dump_file: Path, tmp_path: Path) -> None:
    out = tmp_path / "boloes.js"
    count = build_web_boloes(dump_file, output=out)
    assert count == 2  # ignora a QUINA

    payload = _load_payload(out)
    precos = [b["preco"] for b in payload["boloes"]]
    assert precos == sorted(precos)
    assert payload["concurso"] == 3100
    assert payload["premio_estimado"] == 1_000_000_000.0


def test_dezenas_are_unique_and_sorted(dump_file: Path, tmp_path: Path) -> None:
    out = tmp_path / "boloes.js"
    build_web_boloes(dump_file, output=out)
    payload = _load_payload(out)
    primeiro = payload["boloes"][0]
    assert primeiro["dezenas"] == sorted(set(primeiro["dezenas"]))


def test_missing_modalidade_raises(dump_file: Path, tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        build_web_boloes(dump_file, modalidade="LOTOFACIL", output=tmp_path / "x.js")


def test_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        build_web_boloes(tmp_path / "nao-existe.json", output=tmp_path / "x.js")
