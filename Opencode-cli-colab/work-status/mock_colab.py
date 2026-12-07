"""Deterministic Colab-like servers for failover tests.

- Port 18081: always answers 530 (a dead Cloudflare tunnel).
- Port 18082: answers /v1/models, /props and streams a chat completion.
"""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODEL = "Mock-Qwen4-35B"


class Dead(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(530)
        self.end_headers()
        self.wfile.write(b"origin down")

    def do_POST(self):
        self.send_response(530)
        self.end_headers()
        self.wfile.write(b"origin down")

    def log_message(self, *args):
        pass


class Live(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/v1/models":
            body = {
                "object": "list",
                "data": [
                    {
                        "id": MODEL,
                        "owned_by": "llamacpp",
                        "architecture": {"input_modalities": ["text", "image"]},
                        "meta": {"n_ctx": 196608},
                    }
                ],
            }
        elif self.path == "/props":
            body = {
                "model_alias": MODEL,
                "default_generation_settings": {"n_ctx": 196608},
                "ui_settings": {"max_tokens": 98304},
                "modalities": {"vision": True},
                "chat_template_caps": {"reasoning_effort_levels": ["low", "high", "xhigh"]},
            }
        else:
            self.send_response(404)
            self.end_headers()
            return
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(length) or b"{}")
        if not payload.get("stream"):
            body = {
                "id": "chatcmpl-mock",
                "object": "chat.completion",
                "created": 1,
                "model": MODEL,
                "choices": [{"index": 0, "message": {"role": "assistant", "content": "MOCK_OK"}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 5, "completion_tokens": 2, "total_tokens": 7},
            }
            data = json.dumps(body).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        chunk = {
            "id": "chatcmpl-mock",
            "object": "chat.completion.chunk",
            "created": 1,
            "model": MODEL,
            "choices": [{"index": 0, "delta": {"role": "assistant", "content": "MOCK_OK"}, "finish_reason": None}],
        }
        stop = {
            "id": "chatcmpl-mock",
            "object": "chat.completion.chunk",
            "created": 1,
            "model": MODEL,
            "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 5, "completion_tokens": 2, "total_tokens": 7},
        }
        self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
        self.wfile.write(f"data: {json.dumps(stop)}\n\n".encode())
        self.wfile.write(b"data: [DONE]\n\n")
        self.wfile.flush()

    def log_message(self, *args):
        pass


def serve(port, handler):
    ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever()


threading.Thread(target=serve, args=(18081, Dead), daemon=True).start()
serve(18082, Live)
