"""Load the bundled demo data or user-authored JSON playbooks."""
import json
from pathlib import Path
from typing import Dict, List, Tuple
from common.schemas import PlaybookClause
from common.config import SYNTHETIC_DATA_DIR
from ingestion.pdf_parser import extract_text
from ingestion.cuad_dataset import load_cuad_dataset


def load_playbook(path: str | Path) -> List[PlaybookClause]:
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Unable to read playbook JSON: {exc}") from exc
    if isinstance(raw, dict):
        raw = raw.get("clauses", [])
    if not isinstance(raw, list) or not raw:
        raise ValueError("Playbook must be a non-empty JSON array or an object with a 'clauses' array.")
    clauses = [PlaybookClause(**item) for item in raw]
    if len({c.clause_type.casefold() for c in clauses}) != len(clauses):
        raise ValueError("Playbook clause_type values must be unique.")
    return clauses


def load_synthetic_dataset() -> Tuple[Dict[str, str], List[PlaybookClause], Dict[str, dict]]:
    playbook = load_playbook(SYNTHETIC_DATA_DIR / "playbook.json")
    contracts = {}
    for path in sorted((SYNTHETIC_DATA_DIR / "contracts").glob("*.txt")):
        contracts[path.stem] = extract_text(str(path))
    truth_path = SYNTHETIC_DATA_DIR / "ground_truth.json"
    ground_truth = json.loads(truth_path.read_text(encoding="utf-8")) if truth_path.exists() else {}
    return contracts, playbook, ground_truth
