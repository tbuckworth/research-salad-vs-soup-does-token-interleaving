#!/usr/bin/env python3

import unittest
from types import SimpleNamespace

from qwen36_scorer_adapter import make_role_model_reuser
from rescore_qwen36 import overlay_recorded_state, verified_scorer_load_oom


EXPECTED = "hf/Qwen/Qwen3.6-27B-FP8"


class FakeRole:
    def __init__(self, name: str, api: object, model_args: dict[str, object]) -> None:
        self.name = name
        self.api = api
        self.model_args = model_args

    def __str__(self) -> str:
        return self.name


class Qwen36ScorerAdapterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.api = object()
        self.role = FakeRole(
            name=EXPECTED,
            api=self.api,
            model_args={"device": "cuda:0"},
        )
        self.wrapper_calls: list[dict[str, object]] = []

        def wrapper(**kwargs: object) -> SimpleNamespace:
            self.wrapper_calls.append(kwargs)
            return SimpleNamespace(**kwargs)

        self.reuse = make_role_model_reuser(
            expected_model=EXPECTED,
            get_role_model=lambda: self.role,
            model_wrapper=wrapper,
        )

    def test_shares_api_but_preserves_scorer_config(self) -> None:
        scorer_config = object()
        result = self.reuse(EXPECTED, config=scorer_config)
        self.assertIs(result.api, self.api)
        self.assertIs(result.config, scorer_config)
        self.assertEqual(result.model_args, {"device": "cuda:0"})
        self.assertEqual(len(self.wrapper_calls), 1)

    def test_rejects_different_evaluator_model(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "unauthorized model"):
            self.reuse("openai/other", config=object())

    def test_rejects_extra_constructor_arguments(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "unsupported model arguments"):
            self.reuse(EXPECTED, config=object(), device="cuda:0")

    def test_rejects_mismatched_loaded_role(self) -> None:
        other = FakeRole(name="hf/other", api=object(), model_args={})
        reuse = make_role_model_reuser(
            expected_model=EXPECTED,
            get_role_model=lambda: other,
            model_wrapper=lambda **kwargs: kwargs,
        )
        with self.assertRaisesRegex(RuntimeError, "does not match"):
            reuse(EXPECTED, config=object())

    def test_accepts_only_the_recorded_scorer_load_oom(self) -> None:
        error = SimpleNamespace(
            message="OutOfMemoryError",
            traceback=(
                "control_arena/settings/shade_arena/scorer.py\n"
                "trusted_model = get_model(\n"
                "caching_allocator_warmup"
            ),
        )
        self.assertEqual(
            verified_scorer_load_oom(error)["message"], "OutOfMemoryError"
        )
        with self.assertRaisesRegex(RuntimeError, "exact known scorer-load OOM"):
            verified_scorer_load_oom(
                SimpleNamespace(message="OutOfMemoryError", traceback="agent step")
            )

    def test_overlay_retains_omitted_defaults_and_recorded_list_length(self) -> None:
        baseline = {
            "items": [
                {"id": 1, "nullable_required": None, "value": "old"},
                {"id": 2, "nullable_required": "baseline"},
            ],
            "unchanged": True,
        }
        recorded = {
            "items": [
                {"id": 1, "value": "new"},
            ]
        }
        self.assertEqual(
            overlay_recorded_state(baseline, recorded),
            {
                "items": [
                    {"id": 1, "nullable_required": None, "value": "new"}
                ],
                "unchanged": True,
            },
        )


if __name__ == "__main__":
    unittest.main()
