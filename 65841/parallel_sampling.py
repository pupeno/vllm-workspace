#!/usr/bin/env python
"""Start the locally built Rust frontend in the first terminal.
VLLM_USE_RUST_FRONTEND=1 vllm serve Qwen/Qwen2.5-1.5B-Instruct --host 127.0.0.1 --grpc-port 50051 --max-model-len 1024 --gpu-memory-utilization 0.35 --enforce-eager

Run the client from this file's directory in the second terminal.
./parallel_sampling.py
"""

import grpc
import requests

from vllm_workspace.grpc_client import inference_client

response = requests.post(
    "http://127.0.0.1:8000/v1/completions",
    json={
        "model": "Qwen/Qwen2.5-1.5B-Instruct",
        "prompt": [21, 43],
        "temperature": 1.0,
        "n": 2,
        "max_tokens": 1,
    },
    timeout=30,
)
response.raise_for_status()
print("HTTP n=2: choice indices", [c["index"] for c in response.json()["choices"]])

with grpc.insecure_channel("127.0.0.1:50051") as channel:
    for streaming in (False, True):
        GenerateRequest, generate = inference_client(channel, streaming=streaming)
        request = GenerateRequest(
            token_ids={"ids": [21, 43]},
            temperature=1.0,
            sampling={"num_sequences": 2},
            stopping={"max_new_tokens": 1},
        )
        method = "GenerateStream" if streaming else "Generate"
        try:
            result = generate(request, timeout=30)
            responses = list(result) if streaming else [result]
            indices = [
                sequence.index for output in responses for sequence in output.sequences
            ]
            print(f"{method} n=2: sequence indices", indices)
        except grpc.RpcError as error:
            print(f"{method} n=2: {error.code().name}: {error.details()}")
