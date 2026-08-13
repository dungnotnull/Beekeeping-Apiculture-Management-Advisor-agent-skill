"""References loader — lightweight RAG grounding over ``/references``.

Loads all ``*.md`` files in ``references/``, indexes them by keyword (title + body
terms), and returns the top-N most relevant chunks for a query within the token budget.
No external embedding model is required; relevance is scored by term-frequency overlap,
which is sufficient for a small, curated knowledge base and keeps the runtime
dependency-free and deterministic.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .context import TurnBudget, estimate_tokens
from .logging_utils import get_logger

_WORD_RE = re.compile(r"[a-z0-9]+")
_STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "for", "on", "with", "is",
    "are", "be", "by", "this", "that", "it", "as", "at", "from", "into", "your",
    "you", "i", "my", "me", "we", "they", "their", "but", "not", "if", "when",
    "how", "what", "do", "does", "can", "should", "will", "than", "then", "so",
    "such", "per", "via", "use", "using", "used", "may", "must", "all", "any",
}


def _tokenize(text: str) -> List[str]:
    return [w for w in _WORD_RE.findall(text.lower()) if w not in _STOPWORDS and len(w) > 2]


@dataclass
class ReferenceDoc:
    name: str
    title: str
    path: Path
    text: str
    terms: Dict[str, int] = field(default_factory=dict)

    @property
    def filename(self) -> str:
        return self.path.name


class ReferencesLoader:
    """Loads and indexes the ``references/`` directory for RAG grounding."""

    def __init__(self, references_dir: Path) -> None:
        self.dir = references_dir
        self._docs: List[ReferenceDoc] = []
        self._logger = get_logger("references")
        self._loaded = False

    def load(self) -> List[ReferenceDoc]:
        if self._loaded:
            return self._docs
        if not self.dir.exists():
            self._logger.warning(
                "references dir not found: %s", self.dir,
                extra={"event": "references_missing", "dir": str(self.dir)},
            )
            self._loaded = True
            return self._docs
        for path in sorted(self.dir.glob("*.md")):
            if path.name.lower() == "readme.md":
                continue
            text = path.read_text(encoding="utf-8-sig")
            first_line = text.splitlines()[0] if text.splitlines() else ""
            title = first_line.lstrip("# ").strip() or path.stem
            terms: Dict[str, int] = {}
            for tok in _tokenize(text):
                terms[tok] = terms.get(tok, 0) + 1
            self._docs.append(
                ReferenceDoc(name=path.stem, title=title, path=path, text=text, terms=terms)
            )
        self._loaded = True
        self._logger.info(
            "loaded %d reference docs", len(self._docs),
            extra={"event": "references_loaded", "count": len(self._docs)},
        )
        return self._docs

    def _score(self, query_terms: List[str], doc: ReferenceDoc) -> float:
        if not doc.terms:
            return 0.0
        score = 0.0
        max_freq = max(doc.terms.values()) if doc.terms else 1
        for term in query_terms:
            freq = doc.terms.get(term, 0)
            if freq:
                score += (1.0 + (freq / max_freq)) * (1.0 / (1.0 + freq * 0.05))
        for term in query_terms:
            if term in doc.name.lower():
                score += 1.5
        return score

    def retrieve(
        self,
        query: str,
        budget: Optional[TurnBudget] = None,
        max_refs: int = 4,
        chunk_tokens: int = 1200,
    ) -> List[ReferenceDoc]:
        """Return the most relevant reference docs, gated by token budget."""
        docs = self.load()
        if not docs:
            return []
        query_terms = _tokenize(query)
        if not query_terms:
            return []
        scored: List[Tuple[float, ReferenceDoc]] = sorted(
            ((self._score(query_terms, doc), doc) for doc in docs),
            key=lambda x: x[0],
            reverse=True,
        )
        selected: List[ReferenceDoc] = []
        for score, doc in scored:
            if score <= 0:
                break
            if budget is not None:
                chunk = self._excerpt(doc, chunk_tokens)
                if not budget.add_reference(chunk, max_refs):
                    break
            else:
                if len(selected) >= max_refs:
                    break
            selected.append(doc)
            if len(selected) >= max_refs:
                break
        self._logger.info(
            "retrieved %d references for query", len(selected),
            extra={"event": "references_retrieved", "count": len(selected),
                   "refs": [d.filename for d in selected]},
        )
        return selected

    @staticmethod
    def _excerpt(doc: ReferenceDoc, max_tokens: int) -> str:
        """Return a truncated excerpt fitting within ``max_tokens``."""
        lines = doc.text.splitlines()
        out: List[str] = []
        used = 0
        for line in lines:
            t = estimate_tokens(line)
            if used + t > max_tokens:
                break
            out.append(line)
            used += t
        return "\n".join(out)
