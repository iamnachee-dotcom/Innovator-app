"""V6 regression tests: lazy Agent Skills, optional focus mode, bounded budgets, HTTP caching."""
from __future__ import annotations
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from frontier_forge.skills_runtime import catalog, route_skills, compose_context, focus_plan
from frontier_forge.efficiency import CachedHTTP, compact_text, prompt_estimate
from frontier_forge.llm import build_research_prompt


class SkillTests(unittest.TestCase):
    def test_catalog_lists_first_party_agent_skills_without_loading_body(self):
        items = catalog()
        names = [x['name'] for x in items]
        self.assertIn('focus-friendly', names)
        self.assertIn('security-review', names)
        self.assertIn('research-provenance', names)
        self.assertGreaterEqual(len(names), 7)
        self.assertTrue(all(len(x['description']) < 220 for x in items))
        self.assertTrue(all(x['kind'] == 'instruction-only' for x in items))

    def test_explicit_adhd_mode_is_opt_in(self):
        goal = 'Build an inventory website and test the app'
        self.assertNotIn('focus-friendly', route_skills(goal, focus_mode=False))
        self.assertIn('focus-friendly', route_skills(goal, focus_mode=True))
        self.assertTrue(focus_plan(goal, focus_mode=True)['next_action'])
        self.assertEqual('standard', focus_plan(goal)['mode'])
        self.assertLessEqual(len(focus_plan(goal, focus_mode=True)['steps']), 5)

    def test_selectively_loaded_context_is_bounded_and_does_not_autoexecute(self):
        result = compose_context('Security test for app source code', max_chars=900)
        self.assertLessEqual(len(result['text']), 900)
        self.assertIn('security-review', result['selected'])
        self.assertNotIn('focus-friendly', result['selected'])
        self.assertEqual(result['kind'], 'untrusted-instruction-data')
        with self.assertRaises(ValueError):
            compose_context('test', requested=['../../etc/passwd'])

    def test_budget_small_and_unchanged_duplicate_detection(self):
        self.assertEqual('ab', compact_text('ab ab', max_chars=40))
        self.assertLessEqual(prompt_estimate('long ' * 2000), 4000)
        p = build_research_prompt({'sector': 'AI', 'title':'x'*9000, 'summary':'y'*12000, 'source_url':'https://github.com/a/b'})
        self.assertLessEqual(len(p), 3000)
        self.assertIn('UNTRUSTED', p)
        self.assertNotIn('x'*1000, p)


class CacheTests(unittest.TestCase):
    def test_reuse_without_second_connection_and_data_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            c = CachedHTTP(Path(d), default_ttl=600)
            count = [0]
            def obtain():
                count[0] += 1
                return b'{"status":"ok"}'
            url = 'https://api.github.com/repos/a/b/releases/latest'
            self.assertEqual(json.loads(c.fetch(url, obtain)), {'status':'ok'})
            self.assertEqual(json.loads(c.fetch(url, obtain)), {'status':'ok'})
            self.assertEqual(count[0], 1)
            self.assertEqual(c.stats()['cache_hits'], 1)
            self.assertEqual(c.stats()['network_requests'], 1)
            # Corrupted cache is rejected and refetched rather than trusted.
            Path(d, c._key(url)+'.json').write_text('{broken', encoding='utf-8')
            self.assertEqual(json.loads(c.fetch(url, obtain)), {'status':'ok'})
            self.assertEqual(count[0], 2)

    def test_non_allowlisted_urls_cannot_be_cached(self):
        with tempfile.TemporaryDirectory() as d:
            c = CachedHTTP(Path(d))
            with self.assertRaises(ValueError):
                c.fetch('https://generativelanguage.googleapis.com/v1beta/models/demo?key=secret', lambda:b'hi')
            self.assertFalse(list(Path(d).iterdir()))

    def test_disabled_cache_does_not_store_payloads(self):
        with tempfile.TemporaryDirectory() as d:
            c = CachedHTTP(Path(d), enabled=False)
            n = [0]
            def f(): n[0]+=1; return b'{}'
            url='https://api.github.com/repos/a/b/releases/latest'
            c.fetch(url, f); c.fetch(url, f)
            self.assertEqual(n[0], 2)
            self.assertEqual(list(Path(d).iterdir()), [])

    def test_same_endpoint_different_query_not_conflated(self):
        with tempfile.TemporaryDirectory() as d:
            c = CachedHTTP(Path(d))
            a='https://api.github.com/search/repositories?q=robots'
            b='https://api.github.com/search/repositories?q=energy'
            self.assertNotEqual(c._key(a), c._key(b))


if __name__ == '__main__': unittest.main()

class AdapterIntegrationTests(unittest.TestCase):
    def test_public_source_adapter_uses_one_connection_on_repeat(self):
        from frontier_forge import sources
        class Reply:
            status=200
            url='https://api.github.com/repos/a/b/releases/latest'
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def read(self,limit):return b'{"name":"release"}'
        with tempfile.TemporaryDirectory() as d:
            c=CachedHTTP(Path(d),default_ttl=600)
            n=[0]
            def fake(*args,**kwargs):
                n[0]+=1
                return Reply()
            with patch.object(sources,'PUBLIC_CACHE',c),patch.object(sources,'urlopen',side_effect=fake):
                self.assertEqual(sources.fetch_json(Reply.url)['name'],'release')
                self.assertEqual(sources.fetch_json(Reply.url)['name'],'release')
            self.assertEqual(n[0],1)

    def test_expired_entry_does_not_pretend_fresh(self):
        t=[1000.0]
        with tempfile.TemporaryDirectory() as d:
            c=CachedHTTP(Path(d),default_ttl=5,clock=lambda:t[0])
            n=[0]
            def get():
                n[0]+=1
                return b'{}'
            url='https://api.github.com/repos/test/release/releases/latest'
            c.fetch(url,get)
            t[0]+=6
            c.fetch(url,get)
            self.assertEqual(n[0],2)

    def test_skill_input_cannot_run_code_or_download_other_skills(self):
        with patch('subprocess.run',side_effect=AssertionError('exec')), \
             patch('urllib.request.urlopen',side_effect=AssertionError('network')):
            context=compose_context('agent security app',max_chars=500)
            self.assertTrue(context['selected'])
            self.assertNotIn('pip install',context['text'])

class PublicFeedCacheTests(unittest.TestCase):
    def test_arxiv_and_youtube_cache_only_allowlisted_feed_paths(self):
        from frontier_forge import feeds
        with tempfile.TemporaryDirectory() as d:
            cache=CachedHTTP(Path(d),default_ttl=900)
            cases=[('https://rss.arxiv.org/rss/cs.AI',b'<rss/>'),
                   ('https://www.youtube.com/feeds/videos.xml?channel_id=UC'+'a'*22,b'<feed/>')]
            for url,raw in cases:
                class Response:
                    status=200
                    def __init__(self,url,raw):self.url=url;self.raw=raw
                    def __enter__(self):return self
                    def __exit__(self,*args):pass
                    def read(self,n):return self.raw
                count=[0]
                def fake(*args,**kwargs):count[0]+=1;return Response(url,raw)
                with patch.object(feeds,'PUBLIC_CACHE',cache),patch.object(feeds,'urlopen',side_effect=fake):
                    self.assertEqual(feeds.fetch_xml(url),raw)
                    self.assertEqual(feeds.fetch_xml(url),raw)
                self.assertEqual(count[0],1)
            with self.assertRaises(ValueError):
                cache.fetch('https://www.youtube.com/watch?v=ABCD',lambda:b'bad')

class InvalidResponseTests(unittest.TestCase):
    def test_malformed_public_json_is_never_reused(self):
        from frontier_forge import sources
        class Reply:
            status=200
            url='https://api.github.com/repos/x/y/releases/latest'
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def read(self,n):return b'{invalid json'
        with tempfile.TemporaryDirectory() as d:
            cache=CachedHTTP(Path(d),default_ttl=600)
            n=[0]
            def fake(*args,**kwargs):n[0]+=1;return Reply()
            with patch.object(sources,'PUBLIC_CACHE',cache),patch.object(sources,'urlopen',side_effect=fake):
                for _ in range(2):
                    with self.assertRaises(sources.SourceError):sources.fetch_json(Reply.url)
            self.assertEqual(n[0],2)
            self.assertFalse(list(Path(d).glob('*.json')))

    def test_malformed_xml_feed_is_never_cached(self):
        from frontier_forge import feeds
        class Reply:
            status=200
            url='https://rss.arxiv.org/rss/cs.AI'
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def read(self,n):return b'<bad'
        with tempfile.TemporaryDirectory() as d:
            cache=CachedHTTP(Path(d),default_ttl=600)
            n=[0]
            def fake(*args,**kwargs):n[0]+=1;return Reply()
            with patch.object(feeds,'PUBLIC_CACHE',cache),patch.object(feeds,'urlopen',side_effect=fake):
                for _ in range(2):
                    with self.assertRaises(feeds.SourceError):feeds.fetch_xml(Reply.url)
            self.assertEqual(n[0],2)
            self.assertFalse(list(Path(d).glob('*.json')))
