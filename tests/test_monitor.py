import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from frontier_forge.monitor import Monitor
from frontier_forge.storage import Store
from frontier_forge.agents import OpportunityAgent
from frontier_forge.models import Discovery
from frontier_forge.sources import stable_id

class MonitorTests(unittest.TestCase):
    def test_sequential_scans_report_new_and_repeat_not_spam(self):
        with tempfile.TemporaryDirectory() as td:
            store=Store(str(Path(td)/"db.sqlite"))
            url='https://github.com/example/repo/releases/tag/1'
            d=Discovery(uid=stable_id('github-release',url),title='Open source framework',source='github-release',source_url=url,
               published_at='2026-11-30',summary='Release',sector='AI')
            monitor=Monitor(store,fetcher=lambda **kw: ([d],[]))
            first=monitor.scan_once()
            second=monitor.scan_once()
            self.assertEqual(first['new'],1)
            self.assertEqual(second['new'],0)
            self.assertEqual(second['fetched'],1)
            self.assertEqual(len(store.list()),1)
            store.close()

    def test_monitor_preserves_rejected_decisions(self):
        with tempfile.TemporaryDirectory() as td:
            store=Store(str(Path(td)/"db.sqlite"))
            url='https://github.com/example/repo/releases/tag/2'
            d=Discovery(uid=stable_id('github-release',url),title='Robot release',source='github-release',source_url=url,
               published_at='2026',summary='A robot framework',sector='Robotics')
            monitor=Monitor(store,fetcher=lambda **kw: ([d],[]))
            monitor.scan_once()
            store.update_status(d.uid,'rejected')
            monitor.scan_once()
            self.assertEqual(store.get(d.uid)['status'],'rejected')
            store.close()

if __name__=='__main__': unittest.main()
