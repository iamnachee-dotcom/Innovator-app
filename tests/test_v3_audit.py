import tempfile
import unittest
from pathlib import Path
from frontier_forge.storage import Store
from frontier_forge.webapp import dashboard

class FeedAuditTests(unittest.TestCase):
    def test_feed_health_persists_across_database_open(self):
        with tempfile.TemporaryDirectory() as d:
            path=str(Path(d)/'data.sqlite')
            with Store(path) as s:
                s.save_feed_report('direct', {'state':'failed','imported':0,'warnings':3})
            with Store(path) as s:
                report=s.latest_feed_report()
                self.assertEqual(report['mode'],'direct')
                self.assertEqual(report['summary']['state'],'failed')
                self.assertIn('No recent successful',dashboard(s,'secret'))
