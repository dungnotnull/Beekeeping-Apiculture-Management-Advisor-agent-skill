"""Tool base class — input schema + deterministic execute handler."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict


class Tool(ABC):
    """Base class for all advisor tools."""

    name: str = ""
    description: str = ""

    @abstractmethod
    def schema(self) -> Dict[str, Any]:
        """Return the JSON-Schema (draft-07) for this tool's input arguments."""

    @abstractmethod
    def execute(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Run the tool with validated ``arguments`` and return a structured result."""

    def as_definition(self) -> Dict[str, Any]:
        """OpenAI-style tool definition for dynamic invocation surfaces."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.schema(),
            },
        }
