#!/usr/bin/env python
"""Start the locally built Rust frontend from any directory in the first terminal.
VLLM_USE_RUST_FRONTEND=1 VLLM_RUST_FRONTEND_PATH=/workspaces/vllm/vllm/rust/target/debug/vllm-rs vllm serve Qwen/Qwen2.5-1.5B-Instruct --host 127.0.0.1 --grpc-port 50051 --max-model-len 1024 --gpu-memory-utilization 0.35 --enforce-eager

Run the client from this file's directory in the second terminal.
./extra_args.py
"""

import json

import grpc
import requests

from vllm_workspace.grpc_client import inference_client

extra = {"example_extension": "blue"}

response = requests.post(
    "http://127.0.0.1:8000/v1/completions",
    json={
        "model": "Qwen/Qwen2.5-1.5B-Instruct",
        "prompt": [21, 43],
        "max_tokens": 1,
        "vllm_xargs": extra,
    },
    timeout=30,
)
response.raise_for_status()
completion_tokens = response.json()["usage"]["completion_tokens"]
print("HTTP:", response.status_code, "generated tokens:", completion_tokens)

with grpc.insecure_channel("127.0.0.1:50051") as channel:
    GenerateRequest, generate = inference_client(channel)
    if "extra_args_json" in GenerateRequest.DESCRIPTOR.fields_by_name:
        request = GenerateRequest(
            token_ids={"ids": [21, 43]},
            stopping={"max_new_tokens": 1},
            extra_args_json=json.dumps(extra),
        )
        output = generate(request, timeout=30).outputs
        print("gRPC generated tokens:", output.num_tokens)
    else:
        print("gRPC: this checkout's GenerateRequest has no extra_args_json field")
