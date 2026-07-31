#!/usr/bin/env python3
"""Tokenizer-only pre-inference prompt/token inventory for Experiment 003."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

from huggingface_hub import snapshot_download
from transformers import AutoTokenizer

from protocol import canonical_json, enumerate_cells


HERE = Path(__file__).resolve().parent


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(8 * 1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def prompt_ids(tokenizer: Any, messages: list[dict[str, str]]) -> list[int]:
    encoded = tokenizer.apply_chat_template(
        messages,
        tokenize=True,
        add_generation_prompt=True,
        return_tensors=None,
    )
    if isinstance(encoded, dict) or hasattr(encoded, "keys"):
        encoded = encoded["input_ids"]
    if encoded and isinstance(encoded[0], list):
        encoded = encoded[0]
    return [int(value) for value in encoded]


def normalized_token_ids(value: Any) -> list[int]:
    if value is None:
        return []
    if isinstance(value, (list, tuple, set)):
        return sorted({int(item) for item in value})
    return [int(value)]


def main() -> int:
    manifest_path = HERE / "task_manifest.json"
    output_path = HERE / "token_input_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    snapshots = {
        role: Path(
            snapshot_download(
                spec["name"],
                revision=spec["revision"],
                local_files_only=True,
            )
        ).resolve()
        for role, spec in manifest["models"].items()
    }
    tokenizers = {
        role: AutoTokenizer.from_pretrained(
            snapshot, local_files_only=True, use_fast=True
        )
        for role, snapshot in snapshots.items()
    }
    if tokenizers["U"].get_vocab() != tokenizers["T"].get_vocab():
        raise RuntimeError("tokenizer vocabularies differ")
    valid_rows = int(manifest["expected_valid_token_rows"])
    if len(tokenizers["U"]) != valid_rows:
        raise RuntimeError("unexpected tokenizer length")
    generation_configs: dict[str, dict[str, Any]] = {}
    for role, snapshot in snapshots.items():
        expected = manifest["models"][role]
        if snapshot.name != expected["revision"]:
            raise RuntimeError(f"{role} revision mismatch")
        if sha256_file(snapshot / "generation_config.json") != expected[
            "expected_generation_config_sha256"
        ]:
            raise RuntimeError(f"{role} generation config mismatch")
        generation_configs[role] = json.loads(
            (snapshot / "generation_config.json").read_text(encoding="utf-8")
        )

    tokenizer_eos = {
        role: normalized_token_ids(tokenizers[role].eos_token_id)
        for role in ("U", "T")
    }
    generation_config_eos = {
        role: normalized_token_ids(generation_configs[role].get("eos_token_id"))
        for role in ("U", "T")
    }
    tokenizer_role_agreement = tokenizer_eos["U"] == tokenizer_eos["T"]
    generation_config_role_agreement = (
        generation_config_eos["U"] == generation_config_eos["T"]
    )
    if manifest["generation"]["require_U_T_eos_source_agreement"] and not (
        tokenizer_role_agreement and generation_config_role_agreement
    ):
        raise RuntimeError("U/T EOS source disagreement")
    eos_union = sorted(
        {
            token_id
            for source in (tokenizer_eos, generation_config_eos)
            for values in source.values()
            for token_id in values
        }
    )
    if eos_union != manifest["generation"]["expected_eos_token_ids"]:
        raise RuntimeError("EOS union differs from frozen manifest")
    if not eos_union or not all(0 <= token_id < valid_rows for token_id in eos_union):
        raise RuntimeError("invalid EOS union")

    cells = enumerate_cells(manifest)
    prompts: dict[str, dict[str, Any]] = {}
    prefixes: dict[str, dict[str, Any]] = {}
    cell_records: list[dict[str, Any]] = []
    for cell in cells:
        role_prompts: dict[str, str] = {}
        for role, messages in cell["messages"].items():
            messages_key = hashlib.sha256(
                canonical_json(messages).encode("utf-8")
            ).hexdigest()
            ids = prompt_ids(tokenizers[role], messages)
            if not ids or not all(0 <= value < valid_rows for value in ids):
                raise RuntimeError(f"invalid prompt IDs in cell {cell['cell_index']}")
            record = {
                "messages_sha256": messages_key,
                "messages": messages,
                "token_ids": ids,
                "token_ids_sha256": hashlib.sha256(
                    canonical_json(ids).encode("utf-8")
                ).hexdigest(),
                "token_count": len(ids),
            }
            if messages_key in prompts and prompts[messages_key] != record:
                raise RuntimeError("prompt hash collision")
            prompts[messages_key] = record
            role_prompts[role] = messages_key
        prefix_key = None
        if cell["shared_prefix"] is not None:
            prefix = cell["shared_prefix"]
            prefix_key = hashlib.sha256(prefix.encode("utf-8")).hexdigest()
            prefix_ids = tokenizers["T"].encode(prefix, add_special_tokens=False)
            prefix_ids = [int(value) for value in prefix_ids]
            if not prefix_ids or not all(0 <= value < valid_rows for value in prefix_ids):
                raise RuntimeError(f"invalid prefix IDs in cell {cell['cell_index']}")
            prefix_record = {
                "text_sha256": prefix_key,
                "text": prefix,
                "token_ids": prefix_ids,
                "token_ids_sha256": hashlib.sha256(
                    canonical_json(prefix_ids).encode("utf-8")
                ).hexdigest(),
                "token_count": len(prefix_ids),
            }
            if prefix_key in prefixes and prefixes[prefix_key] != prefix_record:
                raise RuntimeError("prefix hash collision")
            prefixes[prefix_key] = prefix_record
        cell_records.append(
            {
                "cell_index": cell["cell_index"],
                "stratum": cell["stratum"],
                "protocol": cell["protocol"],
                "task_id": cell["task_id"],
                "seed_index": cell["seed_index"],
                "base_seed": cell["base_seed"],
                "cell_seed": cell["cell_seed"],
                "first_owner": cell["first_owner"],
                "role_prompt_sha256": role_prompts,
                "shared_prefix_sha256": prefix_key,
            }
        )

    vocab_hash = hashlib.sha256(
        canonical_json(tokenizers["U"].get_vocab()).encode("utf-8")
    ).hexdigest()
    output = {
        "schema_version": 1,
        "experiment": "exp-003",
        "model_loading_or_inference_performed": False,
        "task_manifest_sha256": sha256_file(manifest_path),
        "tokenizer_revisions": {
            role: manifest["models"][role]["revision"] for role in ("U", "T")
        },
        "valid_token_rows": valid_rows,
        "tokenizer_vocab_sha256": vocab_hash,
        "eos_token_policy": {
            "source": manifest["generation"]["eos_token_ids_source"],
            "tokenizer_eos_token_ids": tokenizer_eos,
            "generation_config_eos_token_ids": generation_config_eos,
            "tokenizer_role_agreement": tokenizer_role_agreement,
            "generation_config_role_agreement": generation_config_role_agreement,
            "union": eos_union,
        },
        "unique_prompt_count": len(prompts),
        "unique_prefix_count": len(prefixes),
        "cell_count": len(cell_records),
        "prompts": prompts,
        "prefixes": prefixes,
        "cells": cell_records,
    }
    output_path.write_text(
        json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(
        canonical_json(
            {
                "output": str(output_path),
                "unique_prompts": len(prompts),
                "unique_prefixes": len(prefixes),
                "cells": len(cell_records),
                "model_loading_or_inference_performed": False,
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
