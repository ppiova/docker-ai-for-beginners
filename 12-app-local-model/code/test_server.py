"""Tests of the answer service, against a fake model server. No model, no Docker."""

import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import server

FAQS = [
    {"id": "reset-password", "question": "How do I reset my password?", "answer": "Settings > Security."},
    {"id": "refund-policy", "question": "What is your refund policy?", "answer": "Within 14 days."},
]


class FakeModels:
    """Answers /embeddings and /chat/completions like Docker Model Runner, and records calls."""

    def __init__(self):
        self.calls = []
        self.broken = False  # True: answer 200 with a body that is not the OpenAI API's
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                fake.calls.append((self.path, body))
                if fake.broken:
                    out = {"unexpected": True}
                elif self.path.endswith("/embeddings"):
                    out = {"data": [{"embedding": fake.vector(t)} for t in body["input"]]}
                else:
                    out = {"choices": [{"message": {"content": " Go to Settings > Security. "}}]}
                data = json.dumps(out).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}/v1/"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    @staticmethod
    def vector(text):
        # Password text points one way, refund text another, anything else in between.
        t = text.lower()
        if "password" in t:
            return [1.0, 0.0]
        if "refund" in t or "money" in t:
            return [0.0, 1.0]
        return [1.0, 1.0]

    def paths(self):
        return [p for p, _ in self.calls]


class HelpdeskTest(unittest.TestCase):
    def setUp(self):
        self.models = FakeModels()
        self.addCleanup(self.models.httpd.server_close)
        self.addCleanup(self.models.httpd.shutdown)
        self.helpdesk = server.Helpdesk(FAQS, self.models.url, "chat-model",
                                        self.models.url, "embed-model", threshold=0.9)

    def test_close_question_is_answered_by_the_chat_model(self):
        out = self.helpdesk.ask("I forgot my password")
        self.assertEqual(out["source"], "reset-password")
        self.assertEqual(out["answer"], "Go to Settings > Security.")
        self.assertEqual(out["model"], "chat-model")

    def test_chat_gets_only_the_closest_faq_and_thinking_off(self):
        self.helpdesk.ask("I forgot my password")
        _, body = [c for c in self.models.calls if c[0].endswith("/chat/completions")][0]
        self.assertEqual(body["model"], "chat-model")
        self.assertEqual(body["chat_template_kwargs"], {"enable_thinking": False})
        self.assertEqual(body["temperature"], 0)
        system = body["messages"][0]["content"]
        self.assertIn("How do I reset my password?", system)
        self.assertNotIn("refund", system)

    def test_far_question_never_reaches_the_chat_model(self):
        out = self.helpdesk.ask("Do you have an Android app?")
        self.assertIsNone(out["source"])
        self.assertEqual(out["answer"], server.DONT_KNOW)
        self.assertNotIn("/v1/chat/completions", self.models.paths())

    def test_score_at_the_threshold_is_answered(self):
        self.helpdesk.threshold = 1.0  # the password question scores exactly 1.0
        out = self.helpdesk.ask("I forgot my password")
        self.assertEqual((out["score"], out["source"]), (1.0, "reset-password"))

    def test_score_is_rounded_to_two_places(self):
        self.assertEqual(self.helpdesk.ask("Do you have an Android app?")["score"], 0.71)

    def test_zero_vector_scores_zero(self):
        self.assertEqual(server.cosine([0.0, 0.0], [1.0, 0.0]), 0.0)

    def test_faqs_are_embedded_once(self):
        self.helpdesk.ask("I forgot my password")
        self.helpdesk.ask("Can I get my money back?")
        faq_batches = [b for p, b in self.models.calls if p.endswith("/embeddings") and len(b["input"]) == 2]
        self.assertEqual(len(faq_batches), 1)


class HttpTest(unittest.TestCase):
    def setUp(self):
        self.models = FakeModels()
        self.addCleanup(self.models.httpd.server_close)
        self.addCleanup(self.models.httpd.shutdown)

    def start(self, models_url):
        helpdesk = server.Helpdesk(FAQS, models_url, "m", models_url, "e", threshold=0.9)
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(helpdesk))
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        return f"http://127.0.0.1:{httpd.server_address[1]}"

    def get(self, url):
        try:
            with urllib.request.urlopen(url, timeout=10) as resp:
                return resp.status, json.load(resp)
        except urllib.error.HTTPError as err:
            with err:
                return err.code, json.load(err)

    def test_ask(self):
        status, body = self.get(self.start(self.models.url) + "/ask?q=reset%20my%20password")
        self.assertEqual((status, body["source"]), (200, "reset-password"))

    def test_short_question_is_refused(self):
        self.assertEqual(self.get(self.start(self.models.url) + "/ask?q=hi")[0], 422)

    def test_unknown_path(self):
        self.assertEqual(self.get(self.start(self.models.url) + "/")[0], 404)

    def test_model_server_down_is_a_502(self):
        dead = ThreadingHTTPServer(("127.0.0.1", 0), BaseHTTPRequestHandler)
        port = dead.server_address[1]
        dead.server_close()
        status, body = self.get(self.start(f"http://127.0.0.1:{port}/v1/") + "/ask?q=reset%20my%20password")
        self.assertEqual(status, 502)
        self.assertIn("model server", body["error"])


    def test_unexpected_model_answer_is_a_502(self):
        self.models.broken = True
        status, body = self.get(self.start(self.models.url) + "/ask?q=reset%20my%20password")
        self.assertEqual(status, 502)
        self.assertIn("unexpected answer", body["error"])


class FromEnvTest(unittest.TestCase):
    def test_refuses_to_start_without_a_model(self):
        with self.assertRaises(SystemExit) as ctx:
            server.from_env({"LLM_URL": "http://x/v1/", "LLM_MODEL": "m"})
        self.assertIn("EMBED_URL", str(ctx.exception))

    def test_refuses_to_start_without_a_chat_model(self):
        with self.assertRaises(SystemExit) as ctx:
            server.from_env({"EMBED_URL": "http://x/v1/", "EMBED_MODEL": "e"})
        self.assertIn("LLM_URL", str(ctx.exception))
        self.assertIn("LLM_MODEL", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
