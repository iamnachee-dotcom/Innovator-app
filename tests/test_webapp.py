import tempfile
import unittest
from pathlib import Path
from frontier_forge.storage import Store
from frontier_forge.webapp import dashboard
from frontier_forge.agents import OpportunityAgent
from frontier_forge.models import Discovery
from frontier_forge.sources import stable_id


class DashboardTests(unittest.TestCase):
    def test_html_escaped_and_token_present(self):
        with tempfile.TemporaryDirectory() as temp:
            s = Store(str(Path(temp) / "db.sqlite"))
            d = Discovery(uid=stable_id("test", "https://example.org/x"), title='<img src=x onerror="alert(1)">',
                          source="hacker-news", source_url="https://example.org/x", published_at="",
                          summary="Test", sector="Web", metrics={})
            s.upsert(OpportunityAgent().run(d))
            html = dashboard(s, "secure-csrf")
            self.assertIn("secure-csrf", html)
            self.assertIn("&lt;img", html)
            self.assertNotIn('<img src=x onerror="alert(1)">', html)
            s.close()


if __name__ == "__main__":
    unittest.main()
