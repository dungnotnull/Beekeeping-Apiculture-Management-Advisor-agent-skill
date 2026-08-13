"""Knowledge brain — loads assets/knowledge-brain.json and exposes citation lookup.

Maps each research paper to the reference files, advisors, and tools it grounds, so
advisors can emit traceable, peer-reviewed/extension citations in their results and
summaries (persuasiveness + accuracy).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List

from .logging_utils import get_logger


@dataclass(frozen=True)
class Paper:
    id: str
    year: int
    authors: str
    title: str
    venue: str
    methodology: str
    key_findings: str
    operational_principle: str
    grounds_references: tuple = field(default_factory=tuple)
    grounds_advisors: tuple = field(default_factory=tuple)
    grounds_tools: tuple = field(default_factory=tuple)

    @property
    def citation(self) -> str:
        """Short inline citation, e.g. 'Seeley (1995)'."""
        return f"{self.authors} ({self.year})"

    @property
    def full_citation(self) -> str:
        """Full reference-list citation."""
        return f"{self.authors} ({self.year}). {self.title}. {self.venue}."

    def as_dict(self) -> dict:
        return {
            "id": self.id,
            "citation": self.citation,
            "full_citation": self.full_citation,
            "methodology": self.methodology,
            "operational_principle": self.operational_principle,
        }


class KnowledgeBrain:
    """Loads and indexes the research-paper knowledge brain."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._papers: List[Paper] = []
        self._by_id: Dict[str, Paper] = {}
        self._by_ref: Dict[str, List[Paper]] = {}
        self._by_advisor: Dict[str, List[Paper]] = {}
        self._by_tool: Dict[str, List[Paper]] = {}
        self._logger = get_logger("knowledge_brain")
        self._loaded = False

    def load(self) -> List[Paper]:
        if self._loaded:
            return self._papers
        if not self.path.exists():
            self._logger.warning("knowledge brain not found: %s", self.path,
                                 extra={"event": "knowledge_brain_missing"})
            self._loaded = True
            return self._papers
        with self.path.open("r", encoding="utf-8-sig") as fh:
            data = json.load(fh)
        for raw in data.get("papers", []):
            paper = Paper(
                id=raw["id"],
                year=raw["year"],
                authors=raw["authors"],
                title=raw["title"],
                venue=raw["venue"],
                methodology=raw["methodology"],
                key_findings=raw["key_findings"],
                operational_principle=raw["operational_principle"],
                grounds_references=tuple(raw.get("grounds_references", [])),
                grounds_advisors=tuple(raw.get("grounds_advisors", [])),
                grounds_tools=tuple(raw.get("grounds_tools", [])),
            )
            self._papers.append(paper)
            self._by_id[paper.id] = paper
            for ref in paper.grounds_references:
                self._by_ref.setdefault(ref, []).append(paper)
            for adv in paper.grounds_advisors:
                self._by_advisor.setdefault(adv, []).append(paper)
            for tool in paper.grounds_tools:
                self._by_tool.setdefault(tool, []).append(paper)
        self._loaded = True
        self._logger.info("loaded %d papers", len(self._papers),
                          extra={"event": "knowledge_brain_loaded", "count": len(self._papers)})
        return self._papers

    @property
    def papers(self) -> List[Paper]:
        return self.load()

    def get(self, paper_id: str) -> Paper:
        self.load()
        return self._by_id[paper_id]

    def for_references(self, reference_files: List[str]) -> List[Paper]:
        """Return papers grounding any of the given reference files (deduped, order-stable)."""
        self.load()
        seen: List[Paper] = []
        for ref in reference_files:
            for paper in self._by_ref.get(ref, []):
                if paper not in seen:
                    seen.append(paper)
        return seen

    def for_advisor(self, advisor_name: str) -> List[Paper]:
        self.load()
        return list(self._by_advisor.get(advisor_name, []))

    def for_tool(self, tool_name: str) -> List[Paper]:
        self.load()
        return list(self._by_tool.get(tool_name, []))

    @staticmethod
    def sources_line(papers: List[Paper]) -> str:
        """Compose a 'Sources:' line from a list of papers."""
        if not papers:
            return ""
        cites = ", ".join(f"{p.id} {p.citation}" for p in papers)
        return f"Sources: {cites}."
