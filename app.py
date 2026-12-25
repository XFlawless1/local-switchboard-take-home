"""A tiny local message inbox with a container-friendly health endpoint."""

from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import threading


MAX_BODY_BYTES = 4096
MAX_MESSAGE_CHARS = 1000
MESSAGE_HISTORY = 100
SOCKET_TIMEOUT_SECONDS = 5


class MessageStore:
    """Keep the latest messages in memory, safely across request threads."""

    def __init__(self):
        self._messages = deque(maxlen=MESSAGE_HISTORY)
        self._next_id = 1
        self._lock = threading.Lock()

    def add(self, message):
        with self._lock:
            item = {"id": self._next_id, "message": message}
            self._next_id += 1
            self._messages.append(item)
            return item

    def list(self):
        with self._lock:
            return list(self._messages)


class SwitchboardHandler(BaseHTTPRequestHandler):
    server_version = "LocalSwitchboard/1.0"
    timeout = SOCKET_TIMEOUT_SECONDS

    def do_GET(self):
        if self.path == "/healthz":
            self._respond(200, {"status": "ok"})
        elif self.path == "/messages":
            self._respond(200, {"messages": self.server.store.list()})
        else:
            self._respond(404, {"error": "not_found"})

    def do_POST(self):
        if self.path != "/messages":
            self._respond(404, {"error": "not_found"})
            return

        raw_length = self.headers.get("Content-Length")
        try:
            length = int(raw_length)
        except (TypeError, ValueError):
            self._respond(400, {"error": "content_length_required"})
            return

        if length < 1:
            self._respond(400, {"error": "body_required"})
            return
        if length > MAX_BODY_BYTES:
            self._respond(413, {"error": "body_too_large"})
            return

        body = self.rfile.read(length)
        if len(body) != length:
            self._respond(400, {"error": "incomplete_body"})
            return

        try:
            payload = json.loads(body)
        except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
            self._respond(400, {"error": "invalid_json"})
            return

        message = payload.get("message") if isinstance(payload, dict) else None
        if not isinstance(message, str) or not message.strip():
            self._respond(400, {"error": "message_must_be_nonempty_text"})
            return
        if len(message) > MAX_MESSAGE_CHARS:
            self._respond(400, {"error": "message_too_long", "max_chars": MAX_MESSAGE_CHARS})
            return

        try:
            message.encode("utf-8")
        except UnicodeEncodeError:
            self._respond(400, {"error": "message_must_be_valid_unicode"})
            return

        item = self.server.store.add(message.strip())
        self._respond(201, item)

    def _respond(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


class SwitchboardHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, server_address, store=None):
        self.store = store if store is not None else MessageStore()
        super().__init__(server_address, SwitchboardHandler)


def main():
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8080"))
    server = SwitchboardHTTPServer((host, port))
    print(f"Local Switchboard listening on {host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Local Switchboard", flush=True)
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
