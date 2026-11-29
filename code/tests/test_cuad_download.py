import zipfile

import pytest

from scripts.download_cuad import _safe_extract


def test_cuad_archive_extractor_keeps_only_safe_benchmark_files(tmp_path):
    archive = tmp_path / "cuad.zip"
    destination = tmp_path / "unpacked"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("CUAD_v1/test.json", '{"data": []}')
        bundle.writestr("CUAD_v1/train_separate_questions.json", '{"data": []}')
        bundle.writestr("CUAD_v1/full_contract_pdf/" + "a" * 280 + ".pdf", "ignored")
        bundle.writestr("../../outside.txt", "must not be extracted")

    _safe_extract(archive, destination)

    assert (destination / "test.json").read_text() == '{"data": []}'
    assert (destination / "train_separate_questions.json").is_file()
    assert sorted(path.name for path in destination.iterdir()) == ["test.json", "train_separate_questions.json"]
    assert not (tmp_path.parent / "outside.txt").exists()


def test_cuad_archive_rejects_missing_official_splits(tmp_path):
    archive = tmp_path / "incomplete.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("only-test.json", "{}")
    with pytest.raises(ValueError, match="official train and test"):
        _safe_extract(archive, tmp_path / "out")
