import unittest
from frontier_forge.website import render_pilot_site


class SiteTests(unittest.TestCase):
    def test_website_safe_claims_and_functional_download(self):
        data = {'uid':'a'*20,'title':'<script>alert(1)</script>', 'sector':'AI',
                'summary':'A sample idea with <b>markup</b>', 'source_url':'https://github.com/langchain-ai/langgraph/releases/tag/v1'}
        result = render_pilot_site(data, {'target_user':'researchers'})
        self.assertIn('id="download-brief"', result)
        self.assertIn('id="copy-summary"', result)
        self.assertIn('experimental concept',result.lower())
        self.assertNotIn('<script>alert(1)</script>',result)
        self.assertNotIn('<script src=',result.lower())
        self.assertNotIn('fetch(',result)
