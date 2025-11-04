# Copyright (c) 2025 ByteDance Ltd. and/or its affiliates
# SPDX-License-Identifier: MIT

"""Base classes for tools and tool calling."""

import asyncio
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from functools import cached_property
from typing import TypeAlias, override, List

ParamSchemaValue: TypeAlias = str | list[str] | bool | dict[str, object]
Property: TypeAlias = dict[str, ParamSchemaValue]


class ToolError(Exception):
    """Base class for tool errors."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message: str = message


@dataclass
class ToolExecResult:
    """Intermediate result of a tool execution."""

    output: str | None = None
    error: str | None = None
    error_code: int = 0
    # Flag to indicate output was truncated (helper logic sets this when clipping)
    clipped: bool = False


@dataclass
class ToolResult:
    """Result of a tool execution."""

    call_id: str
    name: str  # Gemini specific field
    success: bool
    result: str | None = None
    error: str | None = None
    id: str | None = None  # OpenAI-specific field


ToolCallArguments = dict[str, str | int | float | dict[str, object] | list[object] | None]


@dataclass
class ToolCall:
    """Represents a parsed tool call."""

    name: str
    call_id: str
    arguments: ToolCallArguments = field(default_factory=dict)
    id: str | None = None

    @override
    def __str__(self) -> str:
        return f"ToolCall(name={self.name}, arguments={self.arguments}, call_id={self.call_id}, id={self.id})"


@dataclass
class ToolParameter:
    """Tool parameter definition."""

    name: str
    type: str | list[str]
    description: str
    enum: list[str] | None = None
    items: dict[str, object] | None = None
    required: bool = True


class Tool(ABC):
    """Base class for all tools."""

    def __init__(self, model_provider: str | None = None):
        self._model_provider = model_provider

    @cached_property
    def model_provider(self) -> str | None:
        return self.get_model_provider()

    @cached_property
    def name(self) -> str:
        return self.get_name()

    @cached_property
    def description(self) -> str:
        return self.get_description()

    @cached_property
    def parameters(self) -> list[ToolParameter]:
        return self.get_parameters()

    def get_model_provider(self) -> str | None:
        """Get the model provider."""
        return self._model_provider

    @abstractmethod
    def get_name(self) -> str:
        """Get the tool name."""
        pass

    @abstractmethod
    def get_description(self) -> str:
        """Get the tool description."""
        pass

    @abstractmethod
    def get_parameters(self) -> list[ToolParameter]:
        """Get the tool parameters."""
        pass

    @abstractmethod
    async def execute(self, arguments: ToolCallArguments) -> ToolExecResult:
        """Execute the tool with given parameters."""
        pass

    def json_definition(self) -> dict[str, object]:
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.get_input_schema(),
        }

    def get_input_schema(self) -> dict[str, object]:
        """Get the input schema for the tool."""
        schema: dict[str, object] = {
            "type": "object",
        }

        properties: dict[str, Property] = {}
        required: list[str] = []

        for param in self.parameters:
            param_schema: Property = {
                "type": param.type,
                "description": param.description,
            }

            # For OpenAI strict mode, all params must be in 'required'.
            # Optional params are made "nullable" to be compliant.
            if self.model_provider == "openai":
                required.append(param.name)
                if not param.required:
                    current_type = param_schema["type"]
                    if isinstance(current_type, str):
                        param_schema["type"] = [current_type, "null"]
                    elif isinstance(current_type, list) and "null" not in current_type:
                        param_schema["type"] = list(current_type) + ["null"]
            elif param.required:
                required.append(param.name)

            if param.enum:
                param_schema["enum"] = param.enum

            if param.items:
                param_schema["items"] = param.items

            # For OpenAI, nested objects also need additionalProperties: false
            if self.model_provider == "openai" and param.type == "object":
                param_schema["additionalProperties"] = False

            properties[param.name] = param_schema

        schema["properties"] = properties
        if len(required) > 0:
            schema["required"] = required

        # For OpenAI, the top-level schema needs additionalProperties: false
        if self.model_provider == "openai":
            schema["additionalProperties"] = False

        return schema

    async def close(self):
        """Ensure proper tool resource deallocation before task completion."""
        return None  # Using "pass" will trigger a Ruff check error: B027


# ---------------------------------------------------------------------------
# Shared output clipping utilities
# ---------------------------------------------------------------------------

_DEFAULT_MAX_OUTPUT = 8192

def get_max_output_len() -> int:
    """Return global max output length from env or default.

    Environment variable: FM_AGENT_TOOL_MAX_OUTPUT (int)
    """
    raw = os.getenv("FM_AGENT_TOOL_MAX_OUTPUT")
    if not raw:
        return _DEFAULT_MAX_OUTPUT
    try:
        val = int(raw)
        if val > 256:  # enforce minimal sensible lower bound
            return val
    except ValueError:
        pass
    return _DEFAULT_MAX_OUTPUT


def clip_output(text: str | None) -> tuple[str | None, bool]:
    """Clip text if longer than configured max length.

    Returns (possibly clipped text, clipped_flag).
    """
    if text is None:
        return None, False
    limit = get_max_output_len()
    if len(text) <= limit:
        return text, False
    clipped_text = text[:limit] + "\n<output clipped>"
    return clipped_text, True



class ToolExecutor:
    """Tool executor that manages tool execution."""

    def __init__(self, tools: list[Tool]):
        self._tools = tools
        self._tool_map: dict[str, Tool] | None = None

    async def close_tools(self):
        """Ensure all tool resources are properly released."""
        tasks = [tool.close() for tool in self._tools if hasattr(tool, "close")]
        res = await asyncio.gather(*tasks)
        return res

    def _normalize_name(self, name: str) -> str:
        """Normalize tool name by making it lowercase and removing underscores."""
        return name.lower().replace("_", "")

    @property
    def tools(self) -> dict[str, Tool]:
        if self._tool_map is None:
            self._tool_map = {self._normalize_name(tool.name): tool for tool in self._tools}
        return self._tool_map

    async def execute_tool_call(self, tool_call: ToolCall) -> ToolResult:
        """Execute a tool call."""
        normalized_name = self._normalize_name(tool_call.name)
        if normalized_name not in self.tools:
            return ToolResult(
                name=tool_call.name,
                success=False,
                error=f"Tool '{tool_call.name}' not found. Available tools: {[tool.name for tool in self._tools]}",
                call_id=tool_call.call_id,
                id=tool_call.id,
            )

        tool = self.tools[normalized_name]

        try:
            tool_exec_result = await tool.execute(tool_call.arguments)
            return ToolResult(
                name=tool_call.name,
                success=tool_exec_result.error_code == 0,
                result=tool_exec_result.output,
                error=tool_exec_result.error,
                call_id=tool_call.call_id,
                id=tool_call.id,
            )
        except Exception as e:
            return ToolResult(
                name=tool_call.name,
                success=False,
                error=f"Error executing tool '{tool_call.name}': {str(e)}",
                call_id=tool_call.call_id,
                id=tool_call.id,
            )

    async def parallel_tool_call(self, tool_calls: list[ToolCall]) -> list[ToolResult]:
        """Execute tool calls in parallel"""
        return await asyncio.gather(*[self.execute_tool_call(call) for call in tool_calls])

    async def sequential_tool_call(self, tool_calls: list[ToolCall]) -> list[ToolResult]:
        """Execute tool calls in sequential"""
        return [await self.execute_tool_call(call) for call in tool_calls]


class ToolCallParser:
    """Parser for extracting tool calls from LLM responses."""

    @staticmethod
    def parse_tool_calls(response: str) -> List[ToolCall]:
        """Parse tool calls from LLM response.

        Supports multiple formats:
        1. JSON format: {"tool": "name", "arguments": {...}}
        2. Function call format: tool_name(arg1="value1", arg2="value2")
        3. XML format: <tool_call><name>tool_name</name><arguments>...</arguments></tool_call>
        """
        tool_calls = []

        # Try JSON format first
        try:
            # Look for JSON objects in the response
            import json
            import re

            # Find all JSON-like objects
            json_pattern = r'\{[^{}]*\{[^{}]*\}[^{}]*\}|\{[^{}]*\}'
            json_matches = re.findall(json_pattern, response)

            for match in json_matches:
                try:
                    data = json.loads(match)
                    if isinstance(data, dict) and 'tool' in data:
                        tool_calls.append(ToolCall(
                            name=data['tool'],
                            arguments=data.get('arguments', {}),
                            call_id=data.get('call_id', f"call_{len(tool_calls)}")
                        ))
                except json.JSONDecodeError:
                    continue

        except Exception:
            pass

        # Try function call format
        if not tool_calls:
            try:
                # Pattern: tool_name(arg1="value1", arg2="value2")
                func_pattern = r'(\w+)\s*\(([^)]*)\)'
                func_matches = re.findall(func_pattern, response)

                for func_name, args_str in func_matches:
                    if func_name in ['print', 'str', 'int', 'len']:  # Skip Python builtins
                        continue

                    # Parse arguments
                    args = {}
                    if args_str.strip():
                        # Simple argument parsing: arg1="value1", arg2="value2"
                        arg_pairs = [arg.strip() for arg in args_str.split(',')]
                        for pair in arg_pairs:
                            if '=' in pair:
                                key, value = pair.split('=', 1)
                                key = key.strip()
                                value = value.strip()
                                # Remove quotes
                                if value.startswith('"') and value.endswith('"'):
                                    value = value[1:-1]
                                elif value.startswith("'") and value.endswith("'"):
                                    value = value[1:-1]
                                args[key] = value

                    tool_calls.append(ToolCall(
                        name=func_name,
                        arguments=args,
                        call_id=f"call_{len(tool_calls)}"
                    ))

            except Exception:
                pass

        # Try XML format
        if not tool_calls:
            try:
                # Pattern: <tool_call><name>tool_name</name><arguments>...</arguments></tool_call>
                xml_pattern = r'<tool_call>.*?<name>(.*?)</name>.*?<arguments>(.*?)</arguments>.*?</tool_call>'
                xml_matches = re.findall(xml_pattern, response, re.DOTALL)

                for name, args_xml in xml_matches:
                    # Simple XML parsing for arguments
                    arg_pattern = r'<(\w+)>(.*?)</\1>'
                    arg_matches = re.findall(arg_pattern, args_xml)

                    args = {key: value for key, value in arg_matches}

                    tool_calls.append(ToolCall(
                        name=name.strip(),
                        arguments=args,
                        call_id=f"call_{len(tool_calls)}"
                    ))

            except Exception:
                pass

        return tool_calls
