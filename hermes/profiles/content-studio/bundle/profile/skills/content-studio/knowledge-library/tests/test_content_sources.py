import importlib.util
import socket
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location('content_sources', SCRIPTS / 'content_sources.py')
sources = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sources)


class SourceTests(unittest.TestCase):
    def test_reject_unsafe_urls(self):
        for url in ('http://juejin.cn/a', 'https://juejin.cn@evil.test/a', 'https://juejin.cn:444/a', 'https://127.0.0.1/a', 'https://evil.test/a'):
            with self.subTest(url=url), self.assertRaises(sources.SourceError):
                sources.canonical(url, 'juejin')

    def test_public_dns_is_required_even_with_mixed_answers(self):
        answer = [(socket.AF_INET, socket.SOCK_STREAM, 6, '', ('8.8.8.8', 443)), (socket.AF_INET, socket.SOCK_STREAM, 6, '', ('127.0.0.1', 443))]
        with patch.object(sources.socket, 'getaddrinfo', return_value=answer), patch.object(sources, 'PinnedHTTPS') as connection:
            with self.assertRaises(sources.SourceError):
                sources.Client()._fetch('https://juejin.cn/a')
            connection.assert_not_called()

    def test_oversized_response_is_rejected(self):
        class Response:
            status = 200
            def getheader(self, name, default=None): return default
            def read(self, size): return b'x' * size
        connection = unittest.mock.MagicMock()
        connection.getresponse.return_value = Response()
        answer = [(socket.AF_INET, socket.SOCK_STREAM, 6, '', ('8.8.8.8', 443))]
        with patch.object(sources.socket, 'getaddrinfo', return_value=answer), patch.object(sources, 'PinnedHTTPS', return_value=connection):
            with self.assertRaises(sources.SourceError):
                sources.Client()._fetch('https://juejin.cn/a')

    def test_same_host_redirect_is_revalidated_then_followed(self):
        calls = []
        def fake_fetch(url):
            calls.append(url)
            if url == 'https://juejin.cn/old':
                return 301, 'https://juejin.cn/new', b''
            return 200, None, b'final'
        client = sources.Client()
        client._fetch = fake_fetch
        client.robots['https://juejin.cn'] = unittest.mock.MagicMock(can_fetch=lambda *args: True, crawl_delay=lambda *args: None, request_rate=lambda *args: None)
        self.assertEqual(client.get('https://juejin.cn/old', 'juejin'), b'final')
        self.assertEqual(calls, ['https://juejin.cn/old', 'https://juejin.cn/new'])

    def test_cross_host_redirect_is_rejected(self):
        client = sources.Client()
        client._fetch = lambda url: (302, 'https://evil.test/landing', b'') if url == 'https://juejin.cn/a' else (200, None, b'x')
        with self.assertRaises(sources.SourceError):
            client.get('https://juejin.cn/a', 'juejin')

    def test_redirect_loop_and_missing_target_fail_closed(self):
        client = sources.Client()
        client._fetch = lambda url: (301, url, b'')
        client.robots['https://juejin.cn'] = unittest.mock.MagicMock(can_fetch=lambda *args: True, crawl_delay=lambda *args: None, request_rate=lambda *args: None)
        with self.assertRaises(sources.SourceError):
            client.get('https://juejin.cn/a', 'juejin')
        client._fetch = lambda url: (302, None, b'')
        with self.assertRaises(sources.SourceError):
            client.get('https://juejin.cn/a', 'juejin')

    def test_robots_denied_and_unavailable_fail_closed(self):
        client = sources.Client()
        with patch.object(client, '_fetch', return_value=(200, None, b'User-agent: *\nDisallow: /private\n')) as fetch:
            with self.assertRaises(sources.SourceError):
                client.get('https://juejin.cn/private/a', 'juejin')
            self.assertEqual(fetch.call_count, 1)
        with patch.object(sources.Client, '_fetch', return_value=(200, None, b'<html>captcha</html>')):
            with self.assertRaises(sources.SourceError):
                sources.Client().get('https://juejin.cn/a', 'juejin')
        with patch.object(sources.Client, '_fetch', return_value=(404, None, b'')):
            with self.assertRaises(sources.SourceError):
                sources.Client().get('https://juejin.cn/a', 'juejin')

    def test_discovery_deduplicates_and_keeps_provenance(self):
        class Fake:
            def get(self, url, source):
                return b'<a href="/post/1?utm_source=x">A</a><a href="/post/1#x">B</a><a href="https://evil.test/">X</a>'
        result = sources.discover(Fake(), 'juejin', 'https://juejin.cn/column/123')
        self.assertEqual(result['items'], [{'source': 'juejin', 'url': 'https://juejin.cn/post/1', 'discovery_url': 'https://juejin.cn/column/123'}])

    def test_extract_article_and_reject_challenge(self):
        class Fake:
            def get(self, url, source):
                return b'<title>Title</title><nav>ignore</nav><article><p>Hello<br>world</p><script>bad()</script><p>Second</p></article>'
        result = sources.extract(Fake(), 'openai', 'https://openai.com/news/a')
        self.assertEqual(result['text'], 'Hello\nworld\nSecond')
        self.assertEqual(result['title'], 'Title')
        with self.assertRaises(sources.SourceError):
            sources.parse_page(b'<title>Verify you are human</title>')
        with self.assertRaises(sources.SourceError):
            sources.extract(type('F', (), {'get': lambda *args: b'<main>no article</main>'})(), 'openai', 'https://openai.com/a')

    def test_official_feed_uses_existing_parser(self):
        class Fake:
            def get(self, url, source):
                return b'<rss><channel><item><title>A</title><link>https://openai.com/a</link><pubDate>Sun, 29 Nov 2026 12:00:00 GMT</pubDate></item></channel></rss>'
        result = sources.discover(Fake(), 'openai', sources.rss.SOURCES['openai'][0])
        self.assertEqual(result['items'][0]['url'], 'https://openai.com/a')
        self.assertEqual(result['items'][0]['source'], 'openai')

    def test_explicit_terms_confirmation_required(self):
        with patch.object(sys, 'argv', ['content_sources', 'discover', '--source', 'juejin', '--url', 'https://juejin.cn/column/123']):
            with self.assertRaises(SystemExit) as exc:
                sources.main()
            self.assertEqual(exc.exception.code, 2)


if __name__ == '__main__':
    unittest.main()
