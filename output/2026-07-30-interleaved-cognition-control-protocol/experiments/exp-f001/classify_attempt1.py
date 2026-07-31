#!/usr/bin/env python3
"""Apply the frozen preregistration's acceptance precedence to attempt 1."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
SOURCE = HERE / "metrics-attempt1.json"
DESTINATION = HERE / "metrics.json"


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


metrics = json.loads(SOURCE.read_text(encoding="utf-8"))
criteria = metrics["criteria"]
attempt1_verdict = metrics["verdict"]

# Frozen precedence: a controlled-FP32 tolerance failure is a FAIL, even when
# the narrower owner-turn observation holds. The inference script checked the
# owner-only branch first; this classification-only correction changes no
# measurement and launches no model inference.
if criteria["full_followup_pass"]:
    verdict = "PASS"
elif not criteria["controlled_fp32_pass"] or not criteria["incremental_replay_pass"]:
    verdict = "FAIL"
elif criteria["arithmetic_execution_shape_drift_sufficient"]:
    verdict = "SCOPED_CONDITIONAL_PASS_ORIGINAL_BF16_FAIL"
elif criteria["owner_only_scoped_result"]:
    verdict = "OWNER_ONLY_SCOPED_RESULT"
else:
    verdict = "INCONCLUSIVE"

metrics["attempt1_script_verdict"] = attempt1_verdict
metrics["verdict"] = verdict
metrics["classification_correction"] = {
    "classification_only": True,
    "model_inference_performed": False,
    "reason": (
        "Attempt 1 evaluated the owner-only branch before the frozen rule that "
        "any controlled-FP32 tolerance failure is a FAIL."
    ),
    "source_metrics_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
    "frozen_acceptance_precedence": [
        "full_followup_pass",
        "controlled_fp32_or_replay_failure",
        "arithmetic_execution_shape_drift_sufficient",
        "owner_only_scoped_result",
        "inconclusive",
    ],
}
DESTINATION.write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print("CLASSIFICATION " + canonical({
    "attempt1_script_verdict": attempt1_verdict,
    "authoritative_verdict": verdict,
    "criteria": criteria,
    "source_metrics_sha256": metrics["classification_correction"]["source_metrics_sha256"],
}))
