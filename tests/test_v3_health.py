import unittest
from unittest.mock import patch
from urllib.error import URLError
from frontier_forge.health import connectivity_diagnostic, classify_scan


class HealthTests(unittest.TestCase):
    def test_dns_failure_is_reported_without_claimed_success(self):
        with patch('frontier_forge.health.socket.getaddrinfo', side_effect=OSError('no DNS')):
            result = connectivity_diagnostic()
        self.assertEqual(result['direct_network'], 'blocked')
        self.assertTrue(result['checks'])
        self.assertTrue(all(x['status'] == 'dns-failure' for x in result['checks']))

    def test_partial_and_failed_live_status(self):
        self.assertEqual(classify_scan(0, ['GitHub: failed'], attempted=True)['state'], 'failed')
        self.assertEqual(classify_scan(2, ['arXiv: failed'], attempted=True)['state'], 'partial')
        self.assertEqual(classify_scan(2, [], attempted=True)['state'], 'ok')
        self.assertEqual(classify_scan(0, [], attempted=False)['state'], 'not-requested')
