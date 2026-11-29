import json
from pathlib import Path

import pytest

from ingestion.cuad_dataset import (
    CUAD_CATEGORIES,
    category_counts,
    load_cuad_dataset,
)


def _write_split(path: Path, split: str = "test", *, bad_offset: bool = False) -> None:
    context = "The agreement is governed by Delaware law. Either party may audit records."
    start = context.index("Delaware law") + (1 if bad_offset else 0)
    payload = {
        "version": "CUAD v1",
        "data": [{
            "title": "Contract A",
            "paragraphs": [{
                "context": context,
                "qas": [
                    {"question": "Governing Law", "is_impossible": False,
                     "answers": [{"text": "Delaware law", "answer_start": start}]},
                    {"question": "Audit Rights", "is_impossible": True, "answers": []},
                ],
            }],
        }],
    }
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_load_official_squad_style_test_split_and_verify_spans(tmp_path):
    _write_split(tmp_path / "test.json")

    contracts = load_cuad_dataset("test", tmp_path, categories=["Governing Law", "Audit Rights"])

    assert len(contracts) == 1
    contract = contracts[0]
    span = contract.spans_by_category["Governing Law"][0]
    assert contract.split == "test"
    assert contract.text[span.start:span.end] == span.text == "Delaware law"
    assert contract.spans_by_category["Audit Rights"] == []
    assert category_counts(contracts)["Governing Law"] == 1


def test_dataset_loader_rejects_invalid_split_and_unknown_categories(tmp_path):
    _write_split(tmp_path / "test.json")
    with pytest.raises(ValueError, match="split must"):
        load_cuad_dataset("validation", tmp_path)
    with pytest.raises(ValueError, match="Unsupported CUAD categories"):
        load_cuad_dataset("test", tmp_path, categories=["Not a CUAD category"])


def test_dataset_loader_rejects_misaligned_gold_offsets(tmp_path):
    _write_split(tmp_path / "test.json", bad_offset=True)
    with pytest.raises(ValueError, match="offset does not match"):
        load_cuad_dataset("test", tmp_path)


def test_test_split_is_not_silently_replaced_by_train_split(tmp_path):
    _write_split(tmp_path / "train_separate_questions.json", "train")
    with pytest.raises(FileNotFoundError, match="test split was not found"):
        load_cuad_dataset("test", tmp_path)


def test_selected_categories_are_the_original_project_scope():
    assert len(CUAD_CATEGORIES) == 6
    assert "Governing Law" in CUAD_CATEGORIES
