// With the vLLM venv active, start the Rust frontend in one terminal:
//   VLLM_USE_RUST_FRONTEND=1 vllm serve Qwen/Qwen2.5-1.5B-Instruct --host 127.0.0.1 --grpc-port 50051 --max-model-len 1024 --gpu-memory-utilization 0.35 --enforce-eager
// From this file's directory in another terminal, run this client:
//   cargo run

use std::error::Error;

use vllm_proto::generate_request::Prompt;
use vllm_proto::inference_client::InferenceClient;
use vllm_proto::{GenerateRequest, StoppingCriteria};

#[tokio::main(flavor = "current_thread")]
async fn main() -> Result<(), Box<dyn Error>> {
    let request = GenerateRequest {
        prompt: Some(Prompt::Text("Count from one to ten: one,".into())),
        temperature: Some(0.0),
        stream_interval: Some(4),
        stopping: Some(StoppingCriteria {
            max_new_tokens: 10,
            ignore_eos: true,
            ..Default::default()
        }),
        ..Default::default()
    };

    let mut client = InferenceClient::connect("http://127.0.0.1:50051").await?;
    let mut stream = client.generate_stream(request).await?.into_inner();
    let mut sizes = Vec::new();
    while let Some(reply) = stream.message().await? {
        if let Some(output) = reply.outputs.filter(|o| o.num_tokens > 0) {
            sizes.push(output.num_tokens);
        }
    }
    println!("Tokens per message: {sizes:?}");
    Ok(())
}
