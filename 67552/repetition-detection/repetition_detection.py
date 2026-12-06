#!/usr/bin/env python
"""Start vLLM from any directory in the first terminal.
VLLM_USE_RUST_FRONTEND=1 vllm serve Qwen/Qwen2.5-1.5B-Instruct --host 127.0.0.1 --grpc-port 50051 --max-model-len 1024 --gpu-memory-utilization 0.35 --enforce-eager

Run the client from this file's directory in the second terminal.
./repetition_detection.py
"""

import grpc
import requests

from vllm_workspace.grpc_client import inference_client

prompt = [21, 43]
detection = {"min_pattern_size": 1, "max_pattern_size": 1, "min_count": 3}

# Allow only token 7, so repetition is guaranteed before the eight-token limit.
response = requests.post(
    "http://127.0.0.1:8000/v1/completions",
    json={
        "model": "Qwen/Qwen2.5-1.5B-Instruct",
        "prompt": prompt,
        "allowed_token_ids": [7],
        "max_tokens": 8,
        "return_token_ids": True,
        "repetition_detection": detection,
    },
    timeout=30,
)
response.raise_for_status()
choice = response.json()["choices"][0]
print("HTTP:", choice["token_ids"], choice["finish_reason"])

with grpc.insecure_channel("127.0.0.1:50051") as channel:
    GenerateRequest, generate = inference_client(channel)
    request = GenerateRequest(
        token_ids={"ids": prompt},
        decoding={"allowed_token_ids": [7]},
        stopping={"max_new_tokens": 8},
        response={"output_token_ids": True},
    )
    try:
        request.decoding.MergeFrom(
            type(request.decoding)(repetition_detection=detection)
        )
    except ValueError as error:
        print("gRPC client:", error)

    output = generate(request, timeout=30).outputs
    info = output.finish_info
    print("gRPC:", list(output.token_ids), info.FinishReason.Name(info.finish_reason))
    print("gRPC finish reasons in the schema:", ", ".join(info.FinishReason.keys()))
