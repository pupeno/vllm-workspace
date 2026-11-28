#!/usr/bin/env python3
"""Inspect request validation only. Correct/Wrong describes the supplied schema.
Both definitions can pass this check even after the Step3 parser is fixed.
"""

import json

from pydantic import ValidationError

from vllm.entrypoints.openai.chat_completion.protocol import ChatCompletionRequest


def check_definition(label, properties):
    tool = {
        "type": "function",
        "function": {
            "name": "get_weather",
            "parameters": {"type": "object", "properties": properties},
        },
    }
    try:
        ChatCompletionRequest(
            model="example",
            messages=[{"role": "user", "content": "Weather in London?"}],
            tools=[tool],
        )
        result = "vLLM accepted the request"
    except ValidationError:
        result = "vLLM rejected the request"

    print(f"{label}: properties = {json.dumps(properties)} → {result}")


if __name__ == "__main__":
    check_definition("Correct", {"city": {"type": "string"}})
    check_definition("Wrong", "incorrect tool call definition")
