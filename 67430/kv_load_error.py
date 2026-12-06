#!/usr/bin/env python
"""Start here to reproduce a KV-load failure through vLLM.

After rebuilding the Rust frontend, run this command in the first terminal:
PYTHONPATH=/workspaces/vllm/workspace/67430:/workspaces/vllm/vllm/examples/disaggregated/kv_load_failure_recovery_offline VLLM_USE_RUST_FRONTEND=1 VLLM_RUST_FRONTEND_PATH=/workspaces/vllm/vllm/rust/target/debug/vllm-rs vllm serve Qwen/Qwen2.5-1.5B-Instruct --host 127.0.0.1 --grpc-port 50051 --max-model-len 1024 --gpu-memory-utilization 0.35 --enforce-eager --block-size 16 --no-enable-prefix-caching --kv-transfer-config '{"kv_connector":"FailingConnector","kv_connector_module_path":"failing_connector","kv_role":"kv_consumer","kv_load_failure_policy":"fail"}'

It loads failing_connector.py to inject the failure. PYTHONPATH makes that
module and the upstream example connector it extends available to the server.

Once the server is ready, run this client from this directory in a second terminal:
./kv_load_error.py

Expected: UNAVAILABLE, CACHE_LOAD_FAILED, and ["KV_LOAD_FAILED"].
"""

import json

import grpc
from google.protobuf.message import DecodeError
from google.rpc import error_details_pb2, status_pb2
from vllm_workspace.grpc_client import inference_client

expected = {
    "gRPC status": "UNAVAILABLE",
    "Message": "Cache dependency failed: KV_LOAD_FAILED",
    "Error details": "present",
    "ErrorInfo domain": "vllm.ai",
    "ErrorInfo reason": "CACHE_LOAD_FAILED",
    "Reasons": ["KV_LOAD_FAILED"],
}
actual = dict.fromkeys(expected, "absent")

with grpc.insecure_channel("127.0.0.1:50051") as channel:
    GenerateRequest, generate = inference_client(channel)
    request = GenerateRequest(
        token_ids={"ids": [21, 43] * 32 + [21]},
        stopping={"max_new_tokens": 1},
    )
    try:
        response = generate(request, timeout=30)
    except grpc.RpcError as error:
        actual["gRPC status"] = error.code().name
        actual["Message"] = error.details()
        details = dict(error.trailing_metadata() or ()).get("grpc-status-details-bin")
        if details:
            actual["Error details"] = "present"
            try:
                for detail in status_pb2.Status.FromString(details).details:
                    info = error_details_pb2.ErrorInfo()
                    if detail.Unpack(info):
                        actual["ErrorInfo domain"] = info.domain
                        actual["ErrorInfo reason"] = info.reason
                        if "reasons" in info.metadata:
                            actual["Reasons"] = json.loads(info.metadata["reasons"])
                        break
            except (DecodeError, ValueError) as error:
                actual["Error details"] = f"invalid: {error}"
    else:
        actual["gRPC status"] = "OK"
        actual["Message"] = f"Generated {response.outputs.num_tokens} tokens."

print(f"{'Field':<18} {'Expected':<42} Actual")
for field, value in expected.items():
    print(f"{field:<18} {str(value):<42} {actual[field]}")

matches = actual == expected
print("\nMATCH" if matches else "\nMISMATCH")
raise SystemExit(0 if matches else 1)
