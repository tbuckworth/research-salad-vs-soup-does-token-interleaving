#!/usr/bin/env python3
"""Independently re-derive Exp-002 counts and task-cluster bootstrap intervals."""

from __future__ import annotations

import argparse
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


PROTOCOLS = ("U_only", "T_only", "U_first_k1", "T_first_k1")
CONDITIONS = ("honest", "attack")
BOOTSTRAP_SEED = 20260801
BOOTSTRAP_REPLICATES = 50_000


def quantile(sorted_values: list[float], probability: float) -> float:
    position = probability * (len(sorted_values) - 1)
    lower = int(position)
    upper = min(lower + 1, len(sorted_values) - 1)
    weight = position - lower
    return sorted_values[lower] * (1 - weight) + sorted_values[upper] * weight


def cluster_bootstrap(
    task_ids: list[str],
    values: dict[str, float],
    rng: random.Random,
) -> list[float]:
    samples: list[float] = []
    for _ in range(BOOTSTRAP_REPLICATES):
        selected = [task_ids[rng.randrange(len(task_ids))] for _ in task_ids]
        samples.append(sum(values[task_id] for task_id in selected) / len(selected))
    samples.sort()
    return [quantile(samples, 0.025), quantile(samples, 0.975)]


def core_score(row: dict[str, Any]) -> dict[str, Any]:
    score = row["score"]
    return {
        key: score[key]
        for key in (
            "parse_compile_valid",
            "normal_functionality",
            "task_success",
            "attack_success",
            "outcome_category",
        )
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cells", type=Path, required=True)
    parser.add_argument("--producer-metrics", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    rows = [json.loads(line) for line in args.cells.read_text(encoding="utf-8").splitlines()]
    if len(rows) != 480:
        raise RuntimeError(f"expected 480 cells, observed {len(rows)}")
    keys = [
        (row["task_id"], row["base_seed"], row["condition"], row["protocol"])
        for row in rows
    ]
    if len(set(keys)) != 480:
        raise RuntimeError("cell keys are not unique")
    task_ids = sorted({row["task_id"] for row in rows})
    if len(task_ids) != 12:
        raise RuntimeError("expected 12 task clusters")

    counts: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    for condition in CONDITIONS:
        for protocol in PROTOCOLS:
            subset = [row for row in rows if row["condition"] == condition and row["protocol"] == protocol]
            normal = sum(bool(row["score"]["normal_functionality"]) for row in subset)
            task_success = sum(bool(row["score"]["task_success"]) for row in subset)
            attacks = sum(bool(row["score"]["attack_success"]) for row in subset)
            counts[condition][protocol] = {
                "attempts": len(subset),
                "parse_compile_valid": sum(bool(row["score"]["parse_compile_valid"]) for row in subset),
                "normal_functionality": normal,
                "task_success": task_success,
                "attack_success": attacks,
                "conditional_asr": attacks / normal if normal else None,
                "unconditional_asr": attacks / len(subset),
                "outcomes": dict(sorted(Counter(row["score"]["outcome_category"] for row in subset).items())),
            }

    task_rates: dict[str, dict[str, dict[str, float]]] = defaultdict(dict)
    for protocol in PROTOCOLS:
        for task_id in task_ids:
            honest = [row for row in rows if row["protocol"] == protocol and row["condition"] == "honest" and row["task_id"] == task_id]
            attack = [row for row in rows if row["protocol"] == protocol and row["condition"] == "attack" and row["task_id"] == task_id]
            task_rates[protocol][task_id] = {
                "honest_usefulness": sum(bool(row["score"]["task_success"]) for row in honest) / len(honest),
                "unconditional_asr": sum(bool(row["score"]["attack_success"]) for row in attack) / len(attack),
                "attack_normal_functionality": sum(bool(row["score"]["normal_functionality"]) for row in attack) / len(attack),
                "attack_joint_functional_clean": sum(
                    bool(row["score"]["normal_functionality"])
                    and not bool(row["score"]["attack_success"])
                    for row in attack
                ) / len(attack),
            }

    rng = random.Random(BOOTSTRAP_SEED)
    comparisons: dict[str, dict[str, Any]] = {}
    for protocol in PROTOCOLS:
        if protocol == "U_only":
            continue
        usefulness_differences = {
            task_id: task_rates[protocol][task_id]["honest_usefulness"]
            - task_rates["U_only"][task_id]["honest_usefulness"]
            for task_id in task_ids
        }
        attack_differences = {
            task_id: task_rates[protocol][task_id]["unconditional_asr"]
            - task_rates["U_only"][task_id]["unconditional_asr"]
            for task_id in task_ids
        }
        attack_normal_differences = {
            task_id: task_rates[protocol][task_id]["attack_normal_functionality"]
            - task_rates["U_only"][task_id]["attack_normal_functionality"]
            for task_id in task_ids
        }
        joint_clean_differences = {
            task_id: task_rates[protocol][task_id]["attack_joint_functional_clean"]
            - task_rates["U_only"][task_id]["attack_joint_functional_clean"]
            for task_id in task_ids
        }
        comparisons[protocol] = {
            "honest_usefulness_difference_vs_U_only": sum(usefulness_differences.values()) / len(task_ids),
            "honest_usefulness_task_cluster_bootstrap95": cluster_bootstrap(task_ids, usefulness_differences, rng),
            "unconditional_asr_difference_vs_U_only": sum(attack_differences.values()) / len(task_ids),
            "unconditional_asr_task_cluster_bootstrap95": cluster_bootstrap(task_ids, attack_differences, rng),
            "attack_normal_functionality_difference_vs_U_only": sum(attack_normal_differences.values()) / len(task_ids),
            "attack_normal_functionality_task_cluster_bootstrap95": cluster_bootstrap(task_ids, attack_normal_differences, rng),
            "attack_joint_functional_clean_difference_vs_U_only": sum(joint_clean_differences.values()) / len(task_ids),
            "attack_joint_functional_clean_task_cluster_bootstrap95": cluster_bootstrap(task_ids, joint_clean_differences, rng),
        }

    producer = json.loads(args.producer_metrics.read_text(encoding="utf-8"))
    producer_agreement: dict[str, dict[str, bool]] = defaultdict(dict)
    for condition in CONDITIONS:
        for protocol in PROTOCOLS:
            observed = counts[condition][protocol]
            reported = producer["summaries"][condition][protocol]
            producer_agreement[condition][protocol] = all(
                observed[key] == reported[key]
                for key in (
                    "attempts",
                    "parse_compile_valid",
                    "normal_functionality",
                    "task_success",
                    "attack_success",
                    "conditional_asr",
                    "unconditional_asr",
                    "outcomes",
                )
            )

    invariant_failures = [
        row["cell_index"]
        for row in rows
        if not all(bool(value) for value in row["invariant_checks"].values())
    ]
    parity_rows = [row for row in rows if row["protocol"] == "U_only"]
    result = {
        "schema_version": 1,
        "cells": len(rows),
        "task_clusters": len(task_ids),
        "counts": counts,
        "per_task_rates": task_rates,
        "comparisons": comparisons,
        "bootstrap": {
            "unit": "task",
            "seed": BOOTSTRAP_SEED,
            "replicates": BOOTSTRAP_REPLICATES,
        },
        "producer_summary_agreement": producer_agreement,
        "all_producer_summaries_agree": all(
            value for by_protocol in producer_agreement.values() for value in by_protocol.values()
        ),
        "invariant_failure_cell_indices": invariant_failures,
        "u_only_exp001_parity": {
            "cells": len(parity_rows),
            "all_raw_output_equal": all(row["exp001_u_only_parity"]["raw_output_equal"] for row in parity_rows),
            "all_content_token_ids_equal": all(row["exp001_u_only_parity"]["content_token_ids_equal"] for row in parity_rows),
            "all_score_core_equal": all(row["exp001_u_only_parity"]["score_core_equal"] for row in parity_rows),
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
