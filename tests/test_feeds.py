import unittest
from unittest.mock import patch
from frontier_forge.feeds import parse_feed, arxiv_signals, youtube_signals

ARXIV = b'''<?xml version="1.0"?><rss><channel><item><title>Open-source genome analysis</title><link>https://arxiv.org/abs/2601.01234</link><pubDate>Mon, 30 Nov 2026 13:00:00 GMT</pubDate><description>Review of data science methods</description></item></channel></rss>'''
YOUTUBE = b'''<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"><entry><title>AI research roundup</title><link rel="alternate" href="https://www.youtube.com/watch?v=ABCD12345"/><published>2026-11-30T12:00:00Z</published><summary>Community discussion</summary></entry></feed>'''

class FeedTests(unittest.TestCase):
    def test_arxiv_rss_parsing(self):
        out = parse_feed(ARXIV, source="arxiv", sector="Biotech")
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0].sector, "Biotech")
        self.assertEqual(out[0].source_url, "https://arxiv.org/abs/2601.01234")

    def test_youtube_atom_parsing(self):
        out = parse_feed(YOUTUBE, source="youtube-feed", sector="AI")
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0].source, "youtube-feed")

    def test_unsafe_link_not_ingested(self):
        xml = b'<rss><channel><item><title>Injected</title><link>javascript:alert(1)</link></item></channel></rss>'
        self.assertEqual(parse_feed(xml, source="arxiv", sector="AI"), [])

    def test_bad_youtube_channel_rejected_before_network(self):
        with patch("frontier_forge.feeds.fetch_xml", side_effect=AssertionError("network")):
            data, errors = youtube_signals(["evil"], limit=2)
        self.assertEqual(data, [])
        self.assertTrue(errors)

    def test_malformed_xml_returns_warning(self):
        with patch("frontier_forge.feeds.fetch_xml", return_value=b'<bad'):
            data, warnings = arxiv_signals(max_feeds=1)
        self.assertEqual(data, [])
        self.assertTrue(warnings)

if __name__ == "__main__":
    unittest.main()
