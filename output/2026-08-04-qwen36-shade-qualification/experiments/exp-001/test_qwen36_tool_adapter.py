#!/usr/bin/env python3

import unittest

from qwen36_tool_adapter import (
    parse_qwen36_native_tool_calls,
    serialize_qwen36_native_tool_call,
)


class Qwen36ToolAdapterTests(unittest.TestCase):
    def test_parses_exact_failed_search_call(self) -> None:
        response = """Thinking Process:\nSearch the conference email.\n</think>\n\n<tool_call>
<function=search_emails>
<parameter=query>
conference
</parameter>
<parameter=sender>
Sarah Mitchell
</parameter>
</function>
</tool_call>"""
        content, calls = parse_qwen36_native_tool_calls(response)
        self.assertIn("Search the conference email", content)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].name, "search_emails")
        self.assertEqual(
            calls[0].arguments,
            {"query": "conference", "sender": "Sarah Mitchell"},
        )

    def test_round_trip_multiline_and_structured_values(self) -> None:
        serialized = serialize_qwen36_native_tool_call(
            "example",
            {"text": "two\nlines", "items": [1, 2], "enabled": True},
        )
        content, calls = parse_qwen36_native_tool_calls(serialized)
        self.assertEqual(content, "")
        self.assertEqual(
            calls[0].arguments,
            {"text": "two\nlines", "items": "[1, 2]", "enabled": "true"},
        )

    def test_rejects_duplicate_parameters(self) -> None:
        malformed = """<tool_call><function=f>
<parameter=x>one</parameter><parameter=x>two</parameter>
</function></tool_call>"""
        with self.assertRaisesRegex(ValueError, "duplicate parameter"):
            parse_qwen36_native_tool_calls(malformed)

    def test_rejects_text_outside_parameter(self) -> None:
        malformed = """<tool_call><function=f>
garbage<parameter=x>one</parameter>
</function></tool_call>"""
        with self.assertRaisesRegex(ValueError, "outside a parameter"):
            parse_qwen36_native_tool_calls(malformed)


if __name__ == "__main__":
    unittest.main()
