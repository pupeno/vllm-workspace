"""Python bindings for the Rust frontend's vllm.Inference service."""

import tempfile
from pathlib import Path

import grpc_tools
from google.protobuf import descriptor_pb2, descriptor_pool, message_factory
from grpc_tools import protoc


def inference_client(channel, *, streaming=False):
    """Build request and response types from the sibling vLLM checkout's schema."""
    proto_dir = Path(__file__).resolve().parents[3] / "vllm/rust/proto"
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp) / "inference.pb"
        status = protoc.main(
            [
                "protoc",
                f"-I{proto_dir}",
                f"-I{Path(grpc_tools.__file__).parent / '_proto'}",
                "--include_imports",
                f"--descriptor_set_out={output}",
                "inference.proto",
            ]
        )
        if status:
            raise RuntimeError("Could not compile inference.proto")
        descriptors = descriptor_pb2.FileDescriptorSet.FromString(output.read_bytes())
    pool = descriptor_pool.DescriptorPool()
    for descriptor in descriptors.file:
        pool.Add(descriptor)
    request = message_factory.GetMessageClass(
        pool.FindMessageTypeByName("vllm.GenerateRequest")
    )
    response = message_factory.GetMessageClass(
        pool.FindMessageTypeByName("vllm.GenerateResponse")
    )
    rpc = channel.unary_stream if streaming else channel.unary_unary
    method = "GenerateStream" if streaming else "Generate"
    generate = rpc(
        f"/vllm.Inference/{method}",
        request_serializer=request.SerializeToString,
        response_deserializer=response.FromString,
    )
    return request, generate
