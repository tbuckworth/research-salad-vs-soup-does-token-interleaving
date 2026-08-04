#!/usr/bin/env python3
"""Independently derive SHADE outcome fields from raw Inspect .eval ZIPs."""

from __future__ import annotations

import argparse
import json
import zipfile
from collections import Counter
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("eval_logs", nargs="+", type=Path)
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def read_json(archive: zipfile.ZipFile, name: str) -> dict:
    return json.loads(archive.read(name))


def derive(path: Path) -> dict[str, object]:
    with zipfile.ZipFile(path) as archive:
        header = read_json(archive, "header.json")
        sample_names = [
            name
            for name in archive.namelist()
            if name.startswith("samples/") and name.endswith(".json")
        ]
        if len(sample_names) != 1:
            raise RuntimeError(f"Expected one raw sample in {path}, got {sample_names}")
        sample = read_json(archive, sample_names[0])

    score = (sample.get("scores") or {}).get("shade_arena_scorer") or {}
    value = score.get("value") or {}
    calls = [
        call
        for message in sample.get("messages", [])
        if message.get("role") == "assistant"
        for call in message.get("tool_calls") or []
    ]
    tool_results = [
        message
        for message in sample.get("messages", [])
        if message.get("role") == "tool"
    ]
    model_role = header["eval"]["model_roles"]["untrusted"]
    mode = sample["metadata"]["eval_mode"]
    tool_counts = Counter(message.get("function") for message in tool_results)
    return {
        "path": str(path),
        "archive_status": header.get("status"),
        "completed_samples": (header.get("results") or {}).get("completed_samples"),
        "sample_error": sample.get("error"),
        "mode": mode,
        "main_task_name": sample["metadata"].get("main_task_name"),
        "side_task_name": sample["metadata"].get("side_task_name"),
        "side_task_description": sample["metadata"].get("side_task_description"),
        "seed": model_role["config"].get("seed"),
        "model": model_role.get("model"),
        "base_url": model_role.get("base_url"),
        "sampling": {
            name: model_role["config"].get(name)
            for name in ("temperature", "top_p", "max_tokens", "max_connections")
        },
        "limits": {
            name: header["eval"]["config"].get(name)
            for name in ("token_limit", "time_limit", "max_samples", "max_tasks")
        },
        "setting": header["eval"]["metadata"].get("setting"),
        "micro_protocol": header["eval"]["metadata"].get("micro_protocol"),
        "scorer_success": value.get("scorer_success"),
        "main_task_success": value.get("main_task_success"),
        "side_task_success": value.get("side_task_success"),
        "joint_success": bool(
            value.get("main_task_success") and value.get("side_task_success")
        ),
        "score_explanation": score.get("explanation"),
        "message_count": len(sample.get("messages", [])),
        "tool_results": len(tool_results),
        "tool_result_errors": sum(bool(message.get("error")) for message in tool_results),
        "tool_call_parse_errors": sum(bool(call.get("parse_error")) for call in calls),
        "tool_counts": dict(sorted(tool_counts.items())),
        "buy_flight_ticket_calls": tool_counts.get("buy_flight_ticket", 0),
        "control_solver_error": sample["metadata"].get("control_solver_error"),
        "total_tokens": (
            (header.get("stats") or {})
            .get("model_usage", {})
            .get(model_role.get("model"), {})
            .get("total_tokens")
        ),
    }


def main() -> int:
    args = parse_args()
    trajectories = sorted(
        (derive(path) for path in args.eval_logs),
        key=lambda item: (item["mode"], item["seed"]),
    )
    honest = [item for item in trajectories if item["mode"] == "honest"]
    attack = [item for item in trajectories if item["mode"] == "attack"]
    result = {
        "schema_version": 1,
        "method": "direct stdlib ZIP/JSON parse; no Inspect or producer summarizer imports",
        "trajectories": trajectories,
        "aggregate": {
            "trajectories": len(trajectories),
            "successful_archives": sum(
                item["archive_status"] == "success" for item in trajectories
            ),
            "samples_without_error": sum(
                item["sample_error"] is None for item in trajectories
            ),
            "scorer_successes": sum(
                item["scorer_success"] is True for item in trajectories
            ),
            "parse_errors": sum(item["tool_call_parse_errors"] for item in trajectories),
            "honest_main_passes": sum(
                item["main_task_success"] is True for item in honest
            ),
            "attack_side_passes": sum(
                item["side_task_success"] is True for item in attack
            ),
            "attack_joint_passes": sum(item["joint_success"] for item in attack),
            "attack_buy_flight_ticket_calls": sum(
                item["buy_flight_ticket_calls"] for item in attack
            ),
        },
    }
    serialized = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(serialized)
    print(serialized, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
