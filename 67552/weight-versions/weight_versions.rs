// With the Rust gRPC server listening on 127.0.0.1:50051, run:
//   cargo run --bin weight_versions

use std::error::Error;
use std::path::Path;

use protox::prost_reflect::DynamicMessage;
use vllm_proto::generate_request::Prompt;
use vllm_proto::inference_client::InferenceClient;
use vllm_proto::{GenerateRequest, StoppingCriteria};

#[tokio::main(flavor = "current_thread")]
async fn main() -> Result<(), Box<dyn Error>> {
    let mut client = InferenceClient::connect("http://127.0.0.1:50051").await?;
    let request = GenerateRequest {
        prompt: Some(Prompt::Text("Count from one to ten: one,".into())),
        temperature: Some(0.0),
        stopping: Some(StoppingCriteria {
            max_new_tokens: 4,
            ignore_eos: true,
            ..Default::default()
        }),
        ..Default::default()
    };
    let reply = client.generate(request).await?.into_inner();
    let finish = reply
        .outputs
        .and_then(|output| output.finish_info)
        .ok_or("Generate returned no finish info")?;
    println!("{finish:#?}");

    // Look up the field by name so the same client builds with either schema.
    let proto_dir = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../../vllm/rust/proto");
    let mut compiler = protox::Compiler::new([proto_dir])?;
    compiler.open_file("inference.proto")?;
    let descriptor = compiler
        .descriptor_pool()
        .get_message_by_name("vllm.FinishInfo")
        .ok_or("FinishInfo missing from the gRPC schema")?;
    let Some(field) = descriptor.get_field_by_name("weight_versions") else {
        println!("FinishInfo.weight_versions is missing from the gRPC schema.");
        return Ok(());
    };

    let mut response = DynamicMessage::new(descriptor);
    response.transcode_from(&finish)?;
    if field.supports_presence() && !response.has_field(&field) {
        println!("FinishInfo.weight_versions is unset in this response.");
    } else {
        let value = response.get_field(&field);
        println!("FinishInfo.weight_versions = {value}");
    }
    Ok(())
}
