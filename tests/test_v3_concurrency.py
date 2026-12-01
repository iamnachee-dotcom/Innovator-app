import unittest
import threading
import time
from unittest.mock import patch
from frontier_forge.sources import hacker_news, github_releases, SourceError


class ConcurrentFeedTests(unittest.TestCase):
    def test_parallel_hn_items_preserve_requested_order_and_partial_failures(self):
        def get(url, **kw):
            if 'topstories' in url:
                return [5, 4, 3]
            item = int(url.split('/item/')[1].split('.')[0])
            if item == 4:
                raise SourceError('offline')
            return {'id':item, 'type':'story', 'title':'News ' + str(item), 'score':20}
        with patch('frontier_forge.sources.fetch_json',side_effect=get):
            rows, errors = hacker_news(max_stories=3)
        self.assertEqual([x.title for x in rows], ['News 5', 'News 3'])
        self.assertEqual(len(errors), 1)
        self.assertIn('HN item 4', errors[0])

    def test_hn_item_fetches_are_bounded_parallel_not_serial(self):
        active, peak, lock = [0], [0], threading.Lock()
        def get(url, **kw):
            if 'topstories' in url:
                return [5,4,3]
            with lock:
                active[0] += 1
                peak[0] = max(peak[0], active[0])
            time.sleep(0.03)
            with lock:
                active[0] -= 1
            item = int(url.split('/item/')[1].split('.')[0])
            return {'id':item,'type':'story','title':'Item','score':10}
        with patch('frontier_forge.sources.fetch_json',side_effect=get):
            rows, errors = hacker_news(max_stories=3)
        self.assertEqual(len(rows),3)
        self.assertGreaterEqual(peak[0], 2, 'Requests must overlap to avoid serial latency')

    def test_github_bounded_errors_do_not_fail_all(self):
        def get(url, **kw):
            if 'langgraph' in url:
                return {'name':'A', 'tag_name':'v1', 'html_url':'https://github.com/langchain-ai/langgraph/releases/tag/v1'}
            raise SourceError('unavailable')
        with patch('frontier_forge.sources.fetch_json',side_effect=get):
            rows, errors = github_releases(max_repos=3)
        self.assertEqual(len(rows), 1)
        self.assertEqual(len(errors), 2)
