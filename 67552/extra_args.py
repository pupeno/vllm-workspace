#!/usr/bin/env python
"""Start vLLM from any directory in the first terminal.
VLLM_USE_RUST_FRONTEND=1 vllm serve Qwen/Qwen2.5-1.5B-Instruct --host 127.0.0.1 --grpc-port 50051 --max-model-len 1024 --gpu-memory-utilization 0.35 --enforce-eager

Run the client from this file's directory in the second terminal.
./extra_args.py
"""

import grpc
import requests

from grpc_client import inference_client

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
print("HTTP accepted vllm_xargs:", extra)

with grpc.insecure_channel("127.0.0.1:50051") as channel:
    GenerateRequest, generate = inference_client(channel)
    try:
        request = GenerateRequest(
            token_ids={"ids": [21, 43]}, stopping={"max_new_tokens": 1}, extra_args=extra
        )
    except ValueError as error:
        print("gRPC client:", error)
    else:
        generate(request, timeout=30)
        print("gRPC accepted extra_args:", extra)
