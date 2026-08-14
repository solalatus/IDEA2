"""Minimal YAML handoff export for Agent Ontology competency questions."""

import re
from pathlib import Path

import yaml

from utils import hash_from_string


def normalize_cq_text(text):
    """Normalize whitespace for stable IDs and duplicate detection."""
    return re.sub(r"\s+", " ", str(text)).strip()


def cq_id(text):
    return f"cq_{hash_from_string(normalize_cq_text(text))[:12]}"


def export_agent_cqs(cqs, output_path):
    """Write unique CQs using the intentionally small downstream schema."""
    unique = {}
    for item in cqs or []:
        text = item.get("title", item.get("text", "")) if isinstance(item, dict) else item
        normalized = normalize_cq_text(text)
        if normalized:
            unique.setdefault(normalized, {"id": cq_id(normalized), "text": normalized})

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as stream:
        yaml.safe_dump(
            {"competency_questions": list(unique.values())},
            stream,
            sort_keys=False,
            allow_unicode=True,
        )
    return path
