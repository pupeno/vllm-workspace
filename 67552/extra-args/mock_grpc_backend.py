#!/usr/bin/env python
"""Scripted gRPC worker for the cache-transfer reproduction.

Follow the full reproduction instructions in the header of
demo_transfer_params_round_trip.py in this directory.
"""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import grpc
import grpc_tools

checkout = Path(__file__).resolve().parents[3] / "vllm"
sys.path.extend(
    [str(checkout / "rust/proto"), str(Path(grpc_tools.__file__).parent / "_proto")]
)
proto, service = grpc.protos_and_services("inference.proto")

response_transfer_params = {
    "kv_transfer_params": {"remote_block_ids": [42]},
    "ec_transfer_params": {"image-1": {"item_indices": [0], "modality": "image"}},
}


class Worker(service.InferenceServicer):
    def GenerateStream(self, request, context):
        prompt = request.token_ids.ids
        extra_args = json.loads(request.extra_args_json or "{}")
        request_transfer_params = {
            field: extra_args.get(field) for field in response_transfer_params
        }
        print(f"\nReceived gRPC GenerateStream request for prompt tokens {list(prompt)}")
        print(json.dumps(request_transfer_params, indent=2), flush=True)

        yield proto.GenerateResponse(
            prompt_info=proto.PromptInfo(num_prompt_tokens=len(prompt), token_ids=prompt)
        )
        print("Sending one token and these transfer parameters in the final gRPC response")
        print(json.dumps(response_transfer_params, indent=2), flush=True)
        yield proto.GenerateResponse(
            outputs=proto.SequenceOutput(
                token_ids=[17],
                num_tokens=1,
                finish_info=proto.FinishInfo(
                    finish_reason=proto.FinishInfo.LENGTH,
                    num_output_tokens=1,
                    kv_transfer_params_json=json.dumps(
                        response_transfer_params["kv_transfer_params"]
                    ),
                    ec_transfer_params_json=json.dumps(
                        response_transfer_params["ec_transfer_params"]
                    ),
                ),
            )
        )


with ThreadPoolExecutor(max_workers=1) as executor:
    worker = grpc.server(executor)
    service.add_InferenceServicer_to_server(Worker(), worker)
    worker.add_insecure_port("127.0.0.1:50051")
    worker.start()
    print("Scripted gRPC worker listening on 127.0.0.1:50051", flush=True)
    try:
        worker.wait_for_termination()
    except KeyboardInterrupt:
        pass
    finally:
        worker.stop(0).wait()
