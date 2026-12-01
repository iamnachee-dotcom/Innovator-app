import json
import tempfile
import unittest
from pathlib import Path
from frontier_forge.bridge import import_snapshot, parse_snapshot, SnapshotError
from frontier_forge.storage import Store


def valid_record():
    return {'schema_version': 1, 'capture_method': 'connected-github-tool', 'captured_at_utc': '2026-11-30T20:00:00Z',
            'releases': [{'repo': 'langchain-ai/langgraph', 'sector': 'AI', 'release': {
            'html_url': 'https://github.com/langchain-ai/langgraph/releases/tag/v1.0', 'name': 'New release',
            'tag_name': 'v1.0', 'published_at': '2026-11-30T12:00:00Z', 'body': 'Review changes'}}]}


class BridgeTests(unittest.TestCase):
    def test_parses_curated_release_provenance(self):
        result = parse_snapshot(valid_record())
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].source, 'github-release')
        self.assertEqual(result[0].metrics['ingest_transport'], 'user-supplied connector snapshot')
        self.assertEqual(result[0].source_url, 'https://github.com/langchain-ai/langgraph/releases/tag/v1.0')

    def test_rejects_mismatched_release_url(self):
        bad = valid_record()
        bad['releases'][0]['release']['html_url'] = 'https://github.com/attacker/repo/releases/tag/v1.0'
        with self.assertRaises(SnapshotError):
            parse_snapshot(bad)

    def test_rejects_release_path_traversal_and_query(self):
        for url in ('https://github.com/langchain-ai/langgraph/releases/tag/../../private',
                    'https://github.com/langchain-ai/langgraph/releases/tag/v1?evil=yes'):
            bad = valid_record()
            bad['releases'][0]['release']['html_url'] = url
            with self.subTest(url=url), self.assertRaises(SnapshotError):
                parse_snapshot(bad)

    def test_rejects_untrusted_repository_even_if_url_matches(self):
        bad = valid_record()
        bad['releases'][0]['repo'] = 'attacker/repo'
        bad['releases'][0]['release']['html_url'] = 'https://github.com/attacker/repo/releases/tag/v1.0'
        with self.assertRaises(SnapshotError):
            parse_snapshot(bad)

    def test_rejects_bad_snapshot_or_duplicate_records(self):
        bad = valid_record()
        bad['releases'].append(bad['releases'][0])
        with self.assertRaises(SnapshotError):
            parse_snapshot(bad)
        with self.assertRaises(SnapshotError):
            parse_snapshot({'schema_version': 3, 'releases': []})

    def test_import_retains_approval_status_across_reimports(self):
        with tempfile.TemporaryDirectory() as directory:
            src = Path(directory) / 'bridge.json'
            src.write_text(json.dumps(valid_record()), encoding='utf-8')
            db = Store(str(Path(directory) / 'db.sqlite'))
            result = import_snapshot(src, db)
            self.assertEqual(result['new'], 1)
            uid = db.list()[0]['uid']
            db.update_status(uid, 'approved')
            again = import_snapshot(src, db)
            self.assertEqual(again['new'], 0)
            self.assertEqual(db.get(uid)['status'], 'approved')
            db.close()

    def test_limits_file_size(self):
        with tempfile.TemporaryDirectory() as directory:
            src = Path(directory) / 'huge.json'
            src.write_bytes(b' ' * 1000001)
            with self.assertRaises(SnapshotError):
                with Store(str(Path(directory) / 'db.sqlite')) as store:
                    import_snapshot(src, store)
