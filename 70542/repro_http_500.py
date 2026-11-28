#!/usr/bin/env python3
"""Reproduce https://github.com/vllm-project/vllm/issues/70542 over HTTP.

Start the server first:

    vllm serve Qwen/Qwen2.5-1.5B-Instruct --served-model-name m \
        --enable-auto-tool-choice --tool-call-parser step3 \
        --max-model-len 4096 --gpu-memory-utilization 0.5
"""

import requests

TOOL_CALL_TEXT = (
    "<｜tool_calls_begin｜><｜tool_call_begin｜>function<｜tool_sep｜>"
    '<steptml:invoke name="get_weather">'
    '<steptml:parameter name="city">London</steptml:parameter>'
    "</steptml:invoke><｜tool_call_end｜><｜tool_calls_end｜>"
)

for properties in [{"city": {"type": "string"}}, [], "x"]:
    response = requests.post(
        "http://127.0.0.1:8000/v1/chat/completions",
        json={
            "model": "m",
            "messages": [{"role": "user", "content": "Weather in London?"}],
            "tools": [
                {
                    "type": "function",
                    "function": {
                        "name": "get_weather",
                        "parameters": {"type": "object", "properties": properties},
                    },
                }
            ],
            "structured_outputs": {"choice": [TOOL_CALL_TEXT]},
        },
    )
    print(f"properties={properties!r}: HTTP {response.status_code}")
