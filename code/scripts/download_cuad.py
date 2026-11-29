"""Download and safely extract the official CUAD v1 archive (CC BY 4.0)."""
from __future__ import annotations

import argparse
import hashlib
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from ingestion.cuad_dataset import DEFAULT_CUAD_DIR

ARCHIVE_URL = "https://zenodo.org/records/4595826/files/CUAD_v1.zip?download=1"
ARCHIVE_MD5 = "c38f490a984420b8a62600db401fafd5"


def _md5(path: Path) -> str:
    digest = hashlib.md5(usedforsecurity=False)
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _safe_extract(archive: Path, destination: Path) -> None:
    keep = {"train_separate_questions.json", "train.json", "test.json", "category_descriptions.csv"}
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as bundle:
        selected = {}
        for member in bundle.infolist():
            if member.is_dir():
                continue
            basename = Path(member.filename.replace("\\", "/")).name
            if basename in keep:
                if basename in selected:
                    raise ValueError(f"CUAD archive contains duplicate {basename} entries")
                selected[basename] = member
        if "test.json" not in selected or not ({"train_separate_questions.json", "train.json"} & selected.keys()):
            raise ValueError("CUAD archive does not contain the official train and test annotation JSON files")
        for basename, member in selected.items():
            output = destination / basename
            with bundle.open(member) as source, output.open("wb") as target:
                shutil.copyfileobj(source, target)


def download_cuad(destination: str | Path = DEFAULT_CUAD_DIR) -> Path:
    target_dir = Path(destination)
    target_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="cuad-download-") as temporary:
        archive = Path(temporary) / "CUAD_v1.zip"
        request = urllib.request.Request(ARCHIVE_URL, headers={"User-Agent": "ContractPlaybookComparison/1.0"})
        with urllib.request.urlopen(request, timeout=60) as response, archive.open("wb") as target:
            shutil.copyfileobj(response, target)
        actual = _md5(archive)
        if actual != ARCHIVE_MD5:
            raise ValueError(f"CUAD archive checksum mismatch: expected {ARCHIVE_MD5}, got {actual}")
        if not zipfile.is_zipfile(archive):
            raise ValueError("Downloaded CUAD archive is not a valid ZIP file")
        _safe_extract(archive, target_dir)
    return target_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Download and verify official CUAD v1 data locally.")
    parser.add_argument("--destination", type=Path, default=DEFAULT_CUAD_DIR)
    args = parser.parse_args()
    path = download_cuad(args.destination)
    print(f"CUAD v1 downloaded, checksum-verified and extracted to: {path}")


if __name__ == "__main__":
    main()
