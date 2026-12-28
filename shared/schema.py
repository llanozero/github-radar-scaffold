"""Standardized data contracts shared across stages without coupling domain models."""

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class RepoCandidate:
    full_name: str
    url: str
    description: str = ""
    language: str = ""
    stars: int = 0
    license_spdx: str = ""
    topics: list[str] = field(default_factory=list)
    source: str = ""          # "trending" | "search_api"
    pushed_at: str = ""
    is_fork: bool = False
    readme_excerpt: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class EvaluatedRepo:
    full_name: str
    url: str
    stars: int
    language: str
    license_spdx: str
    source: str
    score: int
    summary: str
    architecture_fit: str
    has_mcp_or_api: bool
    license_note: str
    integration_idea: str
    evaluated_at: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
