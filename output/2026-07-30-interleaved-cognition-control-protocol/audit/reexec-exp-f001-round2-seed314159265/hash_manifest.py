#!/usr/bin/env python3
"""Derive frozen tokenizer-dependent trace hashes without model inference."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

from huggingface_hub import snapshot_download
from transformers import AutoTokenizer


HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "trace_manifest.json"
REVISION = "aa8e72537993ba99e69dfaafa59ed015b17504d1"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


raw = MANIFEST.read_bytes()
manifest = json.loads(raw)
snapshot = snapshot_download("Qwen/Qwen2.5-3B-Instruct", revision=REVISION, local_files_only=True)
tokenizer = AutoTokenizer.from_pretrained(snapshot, local_files_only=True, use_fast=True)
traces = {}
for trace in manifest["traces"]:
    ids = tokenizer.encode(trace["continuation_text"], add_special_tokens=False)
    traces[trace["name"]] = {
        "length": len(ids),
        "ids_sha256": digest(canonical(ids)),
        "text_sha256": digest(trace["continuation_text"].encode()),
        "prompt_sha256": {
            role: digest(canonical(trace["messages"][role])) for role in ("U", "T")
        },
    }
print(json.dumps({
    "manifest_file_sha256": digest(raw),
    "manifest_canonical_sha256": digest(canonical(manifest)),
    "valid_rows": len(tokenizer),
    "tokenizer_vocab_size": tokenizer.vocab_size,
    "eos_token_id": tokenizer.eos_token_id,
    "traces": traces,
}, sort_keys=True))
