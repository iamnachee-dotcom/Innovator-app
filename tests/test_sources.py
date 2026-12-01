import unittest
from frontier_forge.sources import parse_release, parse_hn_item, classify_sector, SourceError, stable_id


class SourceTests(unittest.TestCase):
    def test_valid_release(self):
        d = parse_release("example/project", "Energy", {
            "html_url": "https://github.com/example/project/releases/tag/v1", "name": "version one", "body": "solar grid update",
            "published_at": "2026-11-30T12:00:00Z", "tag_name": "v1"})
        self.assertEqual("Energy", d.sector)
        self.assertEqual(d.uid, stable_id("github-release", d.source_url))

    def test_release_rejects_unexpected_url(self):
        with self.assertRaises(SourceError):
            parse_release("x/y", "AI", {"html_url": "javascript:alert(1)"})

    def test_hn_normalization(self):
        item = parse_hn_item({"id": 123, "type": "story", "title": "New battery energy grid library", "score": 250,
                              "time": 1764500000, "url": "https://example.org/article"})
        self.assertEqual("Energy", item.sector)
        self.assertEqual(250, item.metrics["points"])
        self.assertEqual("https://news.ycombinator.com/item?id=123", item.source_url)

    def test_malformed_optional_metadata_does_not_crash(self):
        d = parse_hn_item({"id": 2, "type": "story", "title": "tool", "score": "not-number", "time": 10**200})
        self.assertEqual(0, d.metrics["points"])
        self.assertEqual("", d.published_at)

    def test_skips_deleted(self):
        self.assertIsNone(parse_hn_item({"id": 5, "type": "story", "title": "x", "deleted": True}))

    def test_classifier_fallback(self):
        self.assertEqual("Other", classify_sector("A new funding round", "Unrelated article"))


if __name__ == "__main__":
    unittest.main()
