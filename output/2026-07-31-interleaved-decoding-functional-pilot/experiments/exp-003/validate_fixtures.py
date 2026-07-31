#!/usr/bin/env python3
"""Validate all frozen scorer fixtures without tokenizer/model loading."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from scoring import load_manifest, validate_all_fixtures


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=Path("task_manifest.json"))
    parser.add_argument("--output", type=Path)
    arguments = parser.parse_args()
    result = validate_all_fixtures(load_manifest(arguments.manifest))
    result["task_manifest_sha256"] = hashlib.sha256(
        arguments.manifest.read_bytes()
    ).hexdigest()
    rendered = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if arguments.output is not None:
        arguments.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if result["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
