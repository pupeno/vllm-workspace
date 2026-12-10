#!/usr/bin/env python
"""Show both cache-transfer fields in a completion from the Rust frontend.

1. In terminal 1, start the scripted gRPC worker from this file's directory.
./mock_grpc_backend.py

Wait for "Scripted gRPC worker listening on 127.0.0.1:50051". Leave it running.

2. In terminal 2, start the locally built debug frontend from the vLLM checkout.
./rust/target/debug/vllm-rs serve . --host 127.0.0.1 --port 8000 --skip-tokenizer-init --hf-overrides '{"model_type":"qwen3","vocab_size":128}' --served-model-name test-model --remote-generation-url http://127.0.0.1:50051 --max-model-len 5

Leave the frontend running. Continue when http://127.0.0.1:8000/health returns 200.

3. In terminal 3, run the HTTP client from this file's directory.
./demo_transfer_params_round_trip.py

The script prints the transfer fields it sends to vLLM and the fields it gets
back in the HTTP response. The Rust frontend uses remote-llm to get the
response values from the scripted worker. Stop both servers with Ctrl+C when
you're done.
"""

import json

import requests

url = "http://127.0.0.1:8000/v1/completions"
request_transfer_params = {
    "kv_transfer_params": {"do_remote_decode": True},
    "ec_transfer_params": {"do_remote_encode": True},
}
print(f"Sending transfer parameters in POST {url}")
print(json.dumps(request_transfer_params, indent=2), flush=True)

response = requests.post(
    url,
    json={
        "model": "test-model",
        "prompt": [21, 43],
        "max_tokens": 1,
        **request_transfer_params,
    },
    timeout=30,
)
response.raise_for_status()
completion = response.json()
response_transfer_params = {field: completion.get(field) for field in request_transfer_params}
print(f"\nReceived transfer parameters in the HTTP {response.status_code} response")
print(json.dumps(response_transfer_params, indent=2))
if None in response_transfer_params.values():
    raise SystemExit("Expected both transfer fields in the HTTP response")
