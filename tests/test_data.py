"""Testes do carregamento de dados."""

import json
from pathlib import Path

import pytest

from mega_sena import data


def test_load_real_history() -> None:
    draws = data.load_draws()
    assert len(draws) > 3000
    assert draws[0].concurso == 1
    assert draws == sorted(draws, key=lambda d: d.concurso)


def test_every_draw_has_six_unique_numbers() -> None:
    for draw in data.load_draws():
        assert len(draw.dezenas) == 6
        assert len(set(draw.dezenas)) == 6
        assert all(1 <= num <= 60 for num in draw.dezenas)


def test_virada_draws_are_virada() -> None:
    for draw in data.load_virada_draws():
        assert draw.is_virada


def test_missing_file_raises() -> None:
    with pytest.raises(FileNotFoundError):
        data.load_draws(Path("/caminho/que/nao/existe.json"))


def test_parse_date() -> None:
    assert data._parse_date("31/12/2023").year == 2023
    assert data._parse_date("lixo") is None


def test_draw_from_record_rejects_incomplete(tmp_path: Path) -> None:
    sample = [{"concurso": 1, "data": "31/12/2020", "dezenas": ["01", "02"]}]
    path = tmp_path / "parcial.json"
    path.write_text(json.dumps(sample), encoding="utf-8")
    assert data.load_draws(path) == []
