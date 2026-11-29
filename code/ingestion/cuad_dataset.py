"""Read the official CUAD v1 SQuAD-style annotations without copying data to Git."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable


CUAD_CATEGORIES = (
    "Termination For Convenience",
    "Cap on Liability",
    "Notice Period To Terminate Renewal",
    "Governing Law",
    "Anti-Assignment",
    "Audit Rights",
)

DEFAULT_CUAD_DIR = Path(__file__).resolve().parents[1] / "data" / "external" / "cuad"
SPLIT_FILES = {
    "train": ("train_separate_questions.json", "train.json"),
    "test": ("test.json",),
}


@dataclass(frozen=True)
class CuadSpan:
    text: str
    start: int
    end: int


@dataclass
class CuadContract:
    contract_id: str
    title: str
    text: str
    split: str
    spans_by_category: dict[str, list[CuadSpan]] = field(default_factory=dict)


def _normalize(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()


def _category_from_question(question: str) -> str | None:
    """Resolve official category labels even when represented as natural questions."""
    normalized = _normalize(question)
    for category in CUAD_CATEGORIES:
        key = _normalize(category)
        if normalized == key or key in normalized:
            return category
    aliases = {
        "Cap on Liability": ("limitation of liability", "liability cap"),
        "Notice Period To Terminate Renewal": ("renewal notice period", "notice to terminate renewal"),
        "Termination For Convenience": ("termination for convenience",),
        "Anti-Assignment": ("anti assignment", "assignment consent"),
        "Governing Law": ("governing law",),
        "Audit Rights": ("audit right",),
    }
    return next((category for category, names in aliases.items()
                 if any(_normalize(name) in normalized for name in names)), None)


def _candidate_files(root: Path, split: str) -> Iterable[Path]:
    for name in SPLIT_FILES[split]:
        yield from root.rglob(name)


def _read_split(path: Path, split: str) -> list[CuadContract]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    articles = payload.get("data")
    if not isinstance(articles, list):
        raise ValueError(f"CUAD split {path} must contain a top-level 'data' array")

    contracts: list[CuadContract] = []
    for article in articles:
        title = str(article.get("title") or article.get("document_name") or "").strip()
        if not title:
            raise ValueError(f"CUAD article in {path} has no contract title")
        pieces: list[str] = []
        spans_by_category: dict[str, list[CuadSpan]] = {}
        cursor = 0
        for paragraph in article.get("paragraphs", []):
            context = str(paragraph.get("context") or "")
            if not context:
                continue
            if pieces:
                pieces.append("\n\n")
                cursor += 2
            pieces.append(context)
            for qa in paragraph.get("qas", []):
                category = _category_from_question(str(qa.get("question") or ""))
                if category is None or qa.get("is_impossible", False):
                    continue
                for answer in qa.get("answers", []):
                    span_text = str(answer.get("text") or "")
                    local_start = int(answer.get("answer_start", -1))
                    if not span_text or local_start < 0:
                        continue
                    if context[local_start:local_start + len(span_text)] != span_text:
                        # Keep only verifiable offsets; an unaligned gold span is a data error.
                        raise ValueError(f"CUAD span offset does not match source text in {title} ({category})")
                    spans_by_category.setdefault(category, []).append(
                        CuadSpan(span_text, cursor + local_start, cursor + local_start + len(span_text))
                    )
            cursor += len(context)
        if pieces:
            contracts.append(CuadContract(
                contract_id=Path(title).stem or title,
                title=title,
                text="".join(pieces),
                split=split,
                spans_by_category=spans_by_category,
            ))
    if not contracts:
        raise ValueError(f"CUAD split {path} contains no usable contracts")
    return contracts


def load_cuad_dataset(
    split: str = "test",
    data_dir: str | Path | None = None,
    categories: Iterable[str] | None = None,
) -> list[CuadContract]:
    """Load an official CUAD split. Evaluation defaults to the untouched test split.

    The CUAD archive is intentionally not bundled with this repository. Use the
    documented download command to place it under ``data/external/cuad`` first.
    """
    split = split.casefold()
    if split not in SPLIT_FILES:
        raise ValueError("split must be 'train' or 'test'; do not tune on the test split")
    root = Path(data_dir) if data_dir is not None else DEFAULT_CUAD_DIR
    matches = list(_candidate_files(root, split)) if root.exists() else []
    if not matches:
        raise FileNotFoundError(
            f"CUAD {split} split was not found under {root}. Download and extract CUAD v1 first; see README."
        )
    contracts = _read_split(matches[0], split)
    if categories is not None:
        wanted = set(categories)
        unknown = wanted.difference(CUAD_CATEGORIES)
        if unknown:
            raise ValueError(f"Unsupported CUAD categories: {', '.join(sorted(unknown))}")
        for contract in contracts:
            contract.spans_by_category = {
                category: contract.spans_by_category.get(category, []) for category in wanted
            }
    return contracts


def category_counts(contracts: Iterable[CuadContract]) -> dict[str, int]:
    counts = {category: 0 for category in CUAD_CATEGORIES}
    for contract in contracts:
        for category, spans in contract.spans_by_category.items():
            counts[category] = counts.get(category, 0) + len(spans)
    return counts
