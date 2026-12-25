import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from app import MessageStore, SwitchboardHTTPServer


class SwitchboardTests(unittest.TestCase):
    def setUp(self):
        self.server = SwitchboardHTTPServer(("127.0.0.1", 0), store=MessageStore())
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def request(self, path, method="GET", payload=None):
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = Request(
            self.base_url + path,
            data=data,
            method=method,
            headers={"Content-Type": "application/json"} if data is not None else {},
        )
        try:
            response = urlopen(request, timeout=2)
        except HTTPError as error:
            response = error
        with response:
            return response.status, json.loads(response.read())

    def test_health_endpoint(self):
        status, body = self.request("/healthz")
        self.assertEqual(status, 200)
        self.assertEqual(body, {"status": "ok"})

    def test_messages_can_be_created_and_listed(self):
        status, created = self.request("/messages", "POST", {"message": "hello from a test"})
        self.assertEqual(status, 201)
        self.assertEqual(created, {"id": 1, "message": "hello from a test"})

        status, inbox = self.request("/messages")
        self.assertEqual(status, 200)
        self.assertEqual(inbox["messages"], [created])

    def test_invalid_message_is_rejected(self):
        status, body = self.request("/messages", "POST", {"message": "  "})
        self.assertEqual(status, 400)
        self.assertEqual(body["error"], "message_must_be_nonempty_text")

    def test_invalid_unicode_does_not_enter_inbox(self):
        status, body = self.request("/messages", "POST", {"message": "\ud800"})
        self.assertEqual(status, 400)
        self.assertEqual(body["error"], "message_must_be_valid_unicode")
        self.assertEqual(self.request("/messages"), (200, {"messages": []}))


if __name__ == "__main__":
    unittest.main()
