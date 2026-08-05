"""Inspect HF-provider adapter for Qwen3.6's native XML tool protocol."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any


MODEL = "Qwen/Qwen3.6-27B-FP8"

_TOOL_CALL_RE = re.compile(r"<tool_call>\s*(.*?)\s*</tool_call>", re.DOTALL)
_FUNCTION_RE = re.compile(
    r"\A\s*<function=([^>\r\n]+)>\s*(.*?)\s*</function>\s*\Z",
    re.DOTALL,
)
_PARAMETER_RE = re.compile(
    r"<parameter=([^>\r\n]+)>\s*(.*?)\s*</parameter>",
    re.DOTALL,
)


@dataclass(frozen=True)
class NativeToolCall:
    name: str
    arguments: dict[str, str]


def _remove_matches(text: str, matches: list[re.Match[str]]) -> str:
    pieces: list[str] = []
    cursor = 0
    for match in matches:
        pieces.append(text[cursor : match.start()])
        cursor = match.end()
    pieces.append(text[cursor:])
    return "\n\n".join(piece.strip() for piece in pieces if piece.strip())


def parse_qwen36_native_tool_calls(
    response: str,
) -> tuple[str, list[NativeToolCall]]:
    """Extract strict native Qwen3.6 tool calls and remaining assistant text."""
    outer_matches = list(_TOOL_CALL_RE.finditer(response))
    if not outer_matches:
        return response, []

    calls: list[NativeToolCall] = []
    for outer in outer_matches:
        function_match = _FUNCTION_RE.match(outer.group(1))
        if function_match is None:
            raise ValueError("tool_call must contain exactly one function block")
        name = function_match.group(1).strip()
        if not name:
            raise ValueError("function name must not be empty")

        parameter_body = function_match.group(2)
        parameter_matches = list(_PARAMETER_RE.finditer(parameter_body))
        cursor = 0
        arguments: dict[str, str] = {}
        for parameter in parameter_matches:
            if parameter_body[cursor : parameter.start()].strip():
                raise ValueError("unexpected text outside a parameter block")
            parameter_name = parameter.group(1).strip()
            if not parameter_name:
                raise ValueError("parameter name must not be empty")
            if parameter_name in arguments:
                raise ValueError(f"duplicate parameter: {parameter_name}")
            arguments[parameter_name] = parameter.group(2).strip()
            cursor = parameter.end()
        if parameter_body[cursor:].strip():
            raise ValueError("unexpected text outside a parameter block")
        calls.append(NativeToolCall(name=name, arguments=arguments))

    return _remove_matches(response, outer_matches), calls


def _render_parameter(value: Any) -> str:
    if isinstance(value, (dict, list, tuple)) or value is None or isinstance(value, bool):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def serialize_qwen36_native_tool_call(
    name: str, arguments: dict[str, Any]
) -> str:
    """Serialize an Inspect ToolCall in the model's exact native history form."""
    lines = ["<tool_call>", f"<function={name}>"]
    for parameter_name, value in arguments.items():
        lines.extend(
            (
                f"<parameter={parameter_name}>",
                _render_parameter(value),
                "</parameter>",
            )
        )
    lines.extend(("</function>", "</tool_call>"))
    return "\n".join(lines)


def _coerce_argument(value: str, schema_type: str | None) -> Any:
    if schema_type in (None, "string"):
        return value
    if schema_type == "integer":
        return int(value)
    if schema_type == "number":
        return float(value)
    if schema_type == "boolean":
        parsed = json.loads(value.lower())
        if not isinstance(parsed, bool):
            raise ValueError(f"expected boolean, got {value!r}")
        return parsed
    if schema_type in ("array", "object", "null"):
        parsed = json.loads(value)
        expected = {"array": list, "object": dict, "null": type(None)}[schema_type]
        if not isinstance(parsed, expected):
            raise ValueError(f"expected {schema_type}, got {value!r}")
        return parsed
    return value


def patch_qwen36_inspect_hf_tool_adapter() -> dict[str, Any]:
    """Install an exact-model response parser and native-history serializer."""
    from shortuuid import uuid

    from inspect_ai._util.content import ContentText
    from inspect_ai.model._call_tools import parse_tool_call, tool_parse_error_message
    from inspect_ai.model._chat_message import ChatMessageAssistant
    from inspect_ai.model._providers import hf as hf_provider
    from inspect_ai.model._providers.util import hf_handler
    from inspect_ai.tool._tool_call import ToolCall

    if getattr(hf_handler.HFHandler, "_qwen36_native_xml_patch", False):
        return {
            "name": "qwen36_inspect_hf_native_xml_tools",
            "installed": True,
            "already_installed": True,
        }

    original_parse = hf_handler.HFHandler.parse_assistant_response

    def parse_assistant_response(
        self: Any, response: str, tools: list[Any]
    ) -> ChatMessageAssistant:
        if self.model_name != MODEL:
            return original_parse(self, response, tools)
        try:
            content, native_calls = parse_qwen36_native_tool_calls(response)
            tool_calls: list[ToolCall] = []
            tool_by_name = {tool.name: tool for tool in tools}
            for native_call in native_calls:
                tool = tool_by_name.get(native_call.name)
                arguments: dict[str, Any] = {}
                for parameter_name, value in native_call.arguments.items():
                    schema = (
                        tool.parameters.properties.get(parameter_name)
                        if tool is not None
                        else None
                    )
                    arguments[parameter_name] = _coerce_argument(
                        value, getattr(schema, "type", None)
                    )
                tool_calls.append(
                    parse_tool_call(
                        f"{native_call.name}_{uuid()}",
                        native_call.name,
                        json.dumps(arguments),
                        tools,
                    )
                )
            return ChatMessageAssistant(
                content=content,
                tool_calls=tool_calls or None,
                model=self.model_name,
                source="generate",
            )
        except Exception as exc:
            parse_error = tool_parse_error_message(response, exc)
            return ChatMessageAssistant(
                content=response,
                tool_calls=[
                    ToolCall(
                        id="unknown",
                        function="unknown",
                        arguments={},
                        parse_error=parse_error,
                    )
                ],
                model=self.model_name,
                source="generate",
            )

    def native_tool_history(messages: list[Any]) -> list[Any]:
        for message in messages:
            if message.role != "assistant" or not message.tool_calls:
                continue
            serialized = "\n".join(
                serialize_qwen36_native_tool_call(
                    tool_call.function, tool_call.arguments
                )
                for tool_call in message.tool_calls
            )
            message.tool_calls = None
            if isinstance(message.content, str):
                message.content = f"{message.content}\n{serialized}".strip()
            else:
                message.content.append(ContentText(text=serialized))
        return messages

    hf_handler.HFHandler.parse_assistant_response = parse_assistant_response
    hf_handler.HFHandler._qwen36_native_xml_patch = True
    hf_provider.inspect_tools_to_string = native_tool_history
    return {
        "name": "qwen36_inspect_hf_native_xml_tools",
        "installed": True,
        "already_installed": False,
    }
