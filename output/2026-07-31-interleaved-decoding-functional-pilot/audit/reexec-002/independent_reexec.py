#!/usr/bin/env python3
"""Frozen retry of the independent audit after an unequal-length fixture miss."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
BASE_PATH = (HERE.parent / "reexec" / "independent_reexec.py").resolve()
SPEC = importlib.util.spec_from_file_location("audit_reexec_base", BASE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("unable to load frozen independent implementation")
base = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(base)

base.HERE = HERE
base.HASH_PATH = HERE / "frozen-hashes.txt"
base.LOG_PATH = HERE / "run.log"
base.METRICS_PATH = HERE / "metrics.json"
base.SEED = 161803401
base.TRACE_MESSAGES = copy.deepcopy(base.TRACE_MESSAGES)
base.TRACE_MESSAGES["T"][1]["content"] += (
    " Retain the original crate seal number in every exception entry and in "
    "the final acceptance line."
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(8 * 1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def verify_frozen() -> dict[str, str]:
    expected: dict[str, str] = {}
    for raw in base.HASH_PATH.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            digest, name = line.split(maxsplit=1)
            expected[name] = digest
    required = {
        "preregistration.md",
        "independent_reexec.py",
        "../reexec/independent_reexec.py",
    }
    if set(expected) != required:
        raise RuntimeError("audit retry frozen inventory mismatch")
    actual = {name: sha256_file((HERE / name).resolve()) for name in expected}
    if actual != expected:
        raise RuntimeError(
            "audit retry frozen hash mismatch: "
            + json.dumps({"expected": expected, "actual": actual}, sort_keys=True)
        )
    return actual


base.verify_frozen = verify_frozen


if __name__ == "__main__":
    with base.Capture():
        try:
            raise SystemExit(base.main())
        except SystemExit:
            raise
        except BaseException as error:
            failure = {
                "type": type(error).__name__,
                "message": str(error),
                "traceback": base.traceback.format_exc(),
            }
            base.log("AUDIT_REEXEC_EXCEPTION", failure)
            base.METRICS_PATH.write_text(
                json.dumps(
                    {
                        "audit_reexecution": True,
                        "seed": base.SEED,
                        "paid_api_calls": 0,
                        "verdict": "FAIL",
                        "unhandled_exception": failure,
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
            raise SystemExit(1)
