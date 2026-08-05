#!/usr/bin/env python3
"""Load the frozen Qwen3.6 FP8 revision and test native tool-call generation."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import time
from importlib.metadata import version
from pathlib import Path

import torch
from huggingface_hub import hf_hub_download, model_info
from transformers import AutoModelForMultimodalLM, AutoTokenizer

from qwen36_compat import (
    patch_cuda_device_properties,
    patch_qwen36_dense_fp8_skip_list,
    qwen36_dense_fp8_patch_report,
)


MODEL = "Qwen/Qwen3.6-27B-FP8"
REVISION = "e89b16ebf1988b3d6befa7de50abc2d76f26eb09"


def command_output(command: list[str]) -> str:
    return subprocess.run(
        command, check=False, capture_output=True, text=True, timeout=30
    ).stdout.strip()


def main() -> int:
    for name in (
        "ANTHROPIC_API_KEY",
        "OPENAI_API_KEY",
        "GOOGLE_API_KEY",
        "GEMINI_API_KEY",
        "OPENROUTER_API_KEY",
    ):
        if os.environ.get(name):
            raise RuntimeError(f"Paid API key must be unset: {name}")

    compatibility_patch = patch_cuda_device_properties(torch)
    patch_qwen36_dense_fp8_skip_list()

    resolved = model_info(MODEL, revision=REVISION).sha
    if resolved != REVISION:
        raise RuntimeError(f"Revision mismatch: {resolved}")

    tokenizer_path = hf_hub_download(MODEL, "tokenizer.json", revision=REVISION)
    tokenizer_sha256 = hashlib.sha256(Path(tokenizer_path).read_bytes()).hexdigest()
    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
    model = AutoModelForMultimodalLM.from_pretrained(
        MODEL,
        revision=REVISION,
        device_map="cuda:0",
        low_cpu_mem_usage=True,
        torch_dtype="auto",
    )
    fp8_load_patch = qwen36_dense_fp8_patch_report(model)

    tools = [
        {
            "type": "function",
            "function": {
                "name": "lookup_city",
                "description": "Look up a city by name.",
                "parameters": {
                    "type": "object",
                    "properties": {"city": {"type": "string"}},
                    "required": ["city"],
                },
            },
        }
    ]
    messages = [
        {
            "role": "user",
            "content": "Call lookup_city exactly once for London. Do not answer directly.",
        }
    ]
    inputs = tokenizer.apply_chat_template(
        messages,
        tools=tools,
        add_generation_prompt=True,
        tokenize=True,
        return_dict=True,
        return_tensors="pt",
        enable_thinking=True,
    ).to(model.device)
    with torch.inference_mode():
        generated = model.generate(
            **inputs,
            max_new_tokens=512,
            temperature=1.0,
            top_p=0.95,
            top_k=20,
            do_sample=True,
        )
    new_ids = generated[0, inputs["input_ids"].shape[-1] :]
    raw_text = tokenizer.decode(new_ids, skip_special_tokens=False)
    clean_text = tokenizer.decode(new_ids, skip_special_tokens=True)
    lower = (raw_text + clean_text).lower()
    tool_format_pass = "lookup_city" in lower and "london" in lower

    manifest = {
        "schema_version": 1,
        "timestamp_unix": time.time(),
        "python": platform.python_version(),
        "packages": {
            name: version(name)
            for name in (
                "torch",
                "transformers",
                "huggingface-hub",
                "kernels",
                "kernels-data",
            )
        },
        "compatibility_patches": [compatibility_patch, fp8_load_patch],
        "model": MODEL,
        "requested_revision": REVISION,
        "resolved_revision": resolved,
        "tokenizer_sha256": tokenizer_sha256,
        "cuda_visible_devices": os.environ.get("CUDA_VISIBLE_DEVICES"),
        "nvidia_smi": command_output(
            [
                "nvidia-smi",
                "--query-gpu=name,driver_version,memory.total,memory.free",
                "--format=csv,noheader",
            ]
        ),
        "max_memory_allocated_bytes": torch.cuda.max_memory_allocated(),
        "tool_format_pass": tool_format_pass,
        "raw_text": raw_text,
        "clean_text": clean_text,
    }
    Path("preflight-manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )
    print("PREFLIGHT_MANIFEST=" + json.dumps(manifest, sort_keys=True), flush=True)
    return 0 if tool_format_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
