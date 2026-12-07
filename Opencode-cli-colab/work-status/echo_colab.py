"""Colab-like server that answers with a JSON summary of the request it received.

Used to verify, from the client side, that opencode sends the model, effort
kwargs, vision content, and conversation history we expect. Port 18083.
"""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODEL = "Echo-Qwen4-35B"


def summarize(payload):
    messages = payload.get("messages") or []
    system = ""
    images = 0
    text = []
    for message in messages:
        content = message.get("content")
        if isinstance(content, list):
            for part in content:
                if part.get("type") == "text":
                    text.append(part.get("text", ""))
                elif part.get("type") in ("image_url", "input_image", "image"):
                    images += 1
        elif isinstance(content, str):
            text.append(content)
        if message.get("role") == "system":
            system = content if isinstance(content, str) else json.dumps(content)
    return {
        "received_model": payload.get("model"),
        "chat_template_kwargs": payload.get("chat_template_kwargs"),
        "reasoning_effort": payload.get("reasoning_effort"),
        "message_count": len(messages),
        "roles": [message.get("role") for message in messages],
        "images": images,
        "bearer": bool(payload.get("_auth")),
        "system_has_model": "# Your Model" in system,
        "skill_ids": __import__("re").findall(r"<id>([^<]+)</id>", system),
        "texts": [item[:80] for item in text[-2:]],
    }


class Echo(BaseHTTPRequestHandler):
    def _json(self, body, status=200):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/v1/models":
            self._json(
                {
                    "object": "list",
                    "data": [
                        {
                            "id": MODEL,
                            "owned_by": "llamacpp",
                            "architecture": {"input_modalities": ["text", "image"]},
                            "meta": {"n_ctx": 131072},
                        }
                    ],
                }
            )
        elif self.path == "/props":
            self._json(
                {
                    "model_alias": MODEL,
                    "default_generation_settings": {"n_ctx": 131072},
                    "ui_settings": {"max_tokens": 65536},
                    "modalities": {"vision": True},
                    "chat_template_caps": {
                        "reasoning_effort_levels": ["low", "medium", "high", "xhigh"],
                        "reasoning_effort_rejected": [],
                    },
                }
            )
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(length) or b"{}")
        if self.headers.get("Authorization"):
            payload["_auth"] = True
        summary = summarize(payload)
        content = "ECHO " + json.dumps(summary)
        messages = payload.get("messages") or []
        last_user = ""
        for message in reversed(messages):
            if message.get("role") == "user":
                value = message.get("content")
                last_user = value if isinstance(value, str) else json.dumps(value)
                break
        tool_result = next((message for message in messages if message.get("role") == "tool"), None)
        # Only the newest message can start a new tool turn; a tool result from an
        # earlier turn must not suppress the trigger on a later user message.
        last_role = messages[-1].get("role") if messages else None
        wants_tool = last_role == "user" and "RUNTOOL" in last_user
        wants_sudo = last_role == "user" and "SUDOTOOL" in last_user
        print(f"POST last_user={last_user[:80]!r} last_role={last_role} wants_sudo={wants_sudo}", flush=True)
        if not payload.get("stream"):
            message = (
                {"role": "assistant", "content": None, "tool_calls": [
                    {
                        "id": "call_echo",
                        "type": "function",
                        "function": {
                            "name": "shell",
                            "arguments": '{"command":"sudo -n true"}' if wants_sudo else '{"command":"echo tool-ok"}',
                        },
                    }
                ]}
                if wants_tool or wants_sudo
                else {"role": "assistant", "content": "TOOL_DONE" if tool_result else content}
            )
            self._json(
                {
                    "id": "chatcmpl-echo",
                    "object": "chat.completion",
                    "created": 1,
                    "model": MODEL,
                    "choices": [
                        {"index": 0, "message": message, "finish_reason": "tool_calls" if wants_tool else "stop"}
                    ],
                    "usage": {"prompt_tokens": 5, "completion_tokens": 2, "total_tokens": 7},
                }
            )
            return

        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        thought = {
            "id": "chatcmpl-echo",
            "object": "chat.completion.chunk",
            "created": 1,
            "model": MODEL,
            "choices": [
                {"index": 0, "delta": {"role": "assistant", "reasoning_content": "Echo reasoning block."}, "finish_reason": None}
            ],
        }
        if wants_tool or wants_sudo:
            call = {
                "id": "chatcmpl-echo",
                "object": "chat.completion.chunk",
                "created": 1,
                "model": MODEL,
                "choices": [
                    {
                        "index": 0,
                        "delta": {
                            "tool_calls": [
                                {
                                    "index": 0,
                                    "id": "call_echo",
                                    "type": "function",
                                    "function": {
                                        "name": "shell",
                                        "arguments": '{"command":"sudo -n true"}'
                                        if wants_sudo
                                        else '{"command":"echo tool-ok"}',
                                    },
                                }
                            ]
                        },
                        "finish_reason": None,
                    }
                ],
            }
            stop = {
                "id": "chatcmpl-echo",
                "object": "chat.completion.chunk",
                "created": 1,
                "model": MODEL,
                "choices": [{"index": 0, "delta": {}, "finish_reason": "tool_calls"}],
                "usage": {"prompt_tokens": 5, "completion_tokens": 2, "total_tokens": 7},
            }
            self.wfile.write(f"data: {json.dumps(thought)}\n\n".encode())
            self.wfile.write(f"data: {json.dumps(call)}\n\n".encode())
            self.wfile.write(f"data: {json.dumps(stop)}\n\n".encode())
            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()
            return
        if tool_result is not None:
            content = "TOOL_DONE " + str(tool_result.get("content"))[:200]
        chunk = {
            "id": "chatcmpl-echo",
            "object": "chat.completion.chunk",
            "created": 1,
            "model": MODEL,
            "choices": [{"index": 0, "delta": {"content": content}, "finish_reason": None}],
        }
        stop = {
            "id": "chatcmpl-echo",
            "object": "chat.completion.chunk",
            "created": 1,
            "model": MODEL,
            "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 5, "completion_tokens": 2, "total_tokens": 7},
        }
        self.wfile.write(f"data: {json.dumps(thought)}\n\n".encode())
        self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
        self.wfile.write(f"data: {json.dumps(stop)}\n\n".encode())
        self.wfile.write(b"data: [DONE]\n\n")
        self.wfile.flush()

    def log_message(self, *args):
        pass


ThreadingHTTPServer(("127.0.0.1", 18083), Echo).serve_forever()