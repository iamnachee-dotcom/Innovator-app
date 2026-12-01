import io
import json
import unittest
from frontier_forge.llm import gemini_analysis, GeminiError


class Response:
    def __enter__(self): return self
    def __exit__(self, *args): return None
    def read(self, _length):
        return json.dumps({"candidates": [{"content": {"parts": [{"text": "Two falsifiable experiments."}]}}]}).encode()


class GeminiTests(unittest.TestCase):
    def setUp(self):
        self.record = {"sector": "AI", "title": "A sample", "summary": "A tool release", "source_url": "https://example.org"}

    def test_requires_key(self):
        with self.assertRaises(GeminiError):
            gemini_analysis(self.record, key="", model="gemini-test", transport=lambda *_args, **_kw: Response())

    def test_rejects_model_injection(self):
        with self.assertRaises(GeminiError):
            gemini_analysis(self.record, key="abc", model="gemini/../other", transport=lambda *_args, **_kw: Response())

    def test_transport_and_boundaries(self):
        calls = []
        def fake(req, timeout):
            calls.append((req, timeout))
            return Response()
        output = gemini_analysis(self.record, key="test-not-real", model="gemini-test", transport=fake)
        self.assertIn("falsifiable", output)
        self.assertEqual(1, len(calls))
        self.assertNotIn(b"test-not-real", calls[0][0].data)
        self.assertIn("generativelanguage.googleapis.com", calls[0][0].full_url)


if __name__ == "__main__":
    unittest.main()
