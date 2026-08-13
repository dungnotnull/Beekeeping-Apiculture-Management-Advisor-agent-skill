"""Skill registry — register, resolve, execute, validate advisors and tools.

This implements a modular skill-registry pattern: components register themselves by
name and capability; the router resolves which to run; execution is wrapped with
validation and structured logging. See ``SKILL.md`` for the full registry contract.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Protocol, Tuple

from .errors import RouterError, ToolError, ValidationError
from .jsonschema_lite import validate
from .logging_utils import get_logger, log_event


class AdvisorProtocol(Protocol):
    """Structural contract every registered advisor satisfies."""

    name: str
    methodology: str

    def can_handle(self, query: str) -> float: ...
    def run(self, query: str, context: Any) -> dict: ...


class ToolProtocol(Protocol):
    name: str

    def schema(self) -> dict: ...
    def execute(self, arguments: dict) -> dict: ...


@dataclass
class RegistryEntry:
    name: str
    kind: str  # "advisor" | "tool"
    instance: Any
    capabilities: Tuple[str, ...] = ()


class SkillRegistry:
    """Central registry for advisors and tools."""

    def __init__(self) -> None:
        self._advisors: Dict[str, Any] = {}
        self._tools: Dict[str, Any] = {}
        self._logger = get_logger("registry")

    def register_advisor(self, advisor: Any, capabilities: Tuple[str, ...] = ()) -> None:
        if not getattr(advisor, "name", None):
            raise RouterError("Advisor must expose a non-empty 'name'")
        if advisor.name in self._advisors:
            raise RouterError(f"Advisor already registered: {advisor.name}")
        self._advisors[advisor.name] = advisor
        log_event(self._logger, "advisor_registered", advisor=advisor.name,
                  capabilities=list(capabilities))

    def register_tool(self, tool: Any) -> None:
        if not getattr(tool, "name", None):
            raise ToolError("Tool must expose a non-empty 'name'")
        if tool.name in self._tools:
            raise ToolError(f"Tool already registered: {tool.name}")
        self._tools[tool.name] = tool
        log_event(self._logger, "tool_registered", tool=tool.name)

    def advisors(self) -> List[Any]:
        return list(self._advisors.values())

    def tools(self) -> List[Any]:
        return list(self._tools.values())

    def get_tool(self, name: str) -> Any:
        if name not in self._tools:
            raise ToolError(f"Unknown tool: {name}", fallback=f"Tool {name!r} is not registered.")
        return self._tools[name]

    def get_advisor(self, name: str) -> Any:
        if name not in self._advisors:
            raise RouterError(f"Unknown advisor: {name}")
        return self._advisors[name]

    def invoke_tool(self, name: str, arguments: dict) -> dict:
        tool = self.get_tool(name)
        log_event(self._logger, "tool_invoked", tool=name, tool_args=arguments)
        try:
            tool_schema = tool.schema()
            if tool_schema and "properties" in tool_schema:
                validate(arguments, tool_schema)
            result = tool.execute(arguments)
        except ValidationError:
            raise
        except ToolError:
            raise
        except Exception as exc:
            raise ToolError(
                f"Tool {name} execution failed: {exc}",
                fallback=f"The {name} tool could not complete its computation.",
            ) from exc
        log_event(self._logger, "tool_completed", tool=name)
        return result
