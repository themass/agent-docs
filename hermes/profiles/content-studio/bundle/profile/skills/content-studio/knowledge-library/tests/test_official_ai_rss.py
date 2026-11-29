import importlib.util
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'official_ai_rss.py'
spec = importlib.util.spec_from_file_location('official_ai_rss', SCRIPT)
rss = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rss)


def feed(title='First', link='https://openai.com/news/example?utm_source=rss', date='Sun, 29 Nov 2026 12:00:00 GMT'):
    return f'<rss><channel><item><title>{title}</title><link>{link}</link><pubDate>{date}</pubDate></item></channel></rss>'.encode()


class DiscoveryTest(unittest.TestCase):
    def test_discovery_duplicate_update_and_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / 'feeds.sqlite'
            self.assertEqual(rss.discover('openai', db, feed())['new'], 1)
            self.assertEqual(rss.discover('openai', db, feed(link='https://www.openai.com/news/example#part'))['duplicate'], 1)
            self.assertEqual(rss.discover('openai', db, feed(title='Changed'))['updated'], 1)
            with sqlite3.connect(db) as conn:
                row = conn.execute('SELECT source, url, title, published_at, first_seen, last_seen FROM items').fetchone()
                self.assertEqual(row[:4], ('openai', 'https://openai.com/news/example', 'Changed', '2026-11-29T12:00:00Z'))
                self.assertTrue(row[4] and row[5])

    def test_atom_and_reject_untrusted_links_and_dates(self):
        atom = b'''<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Blog</title><link href="https://huggingface.co/blog/example"/><published>2026-11-29T13:00:00+01:00</published></entry></feed>'''
        records, rejected = rss.parse_feed(atom, 'huggingface')
        self.assertEqual(records[0]['published_at'], '2026-11-29T12:00:00Z')
        self.assertEqual(rejected, 0)
        for link in ('https://evil.example/x', 'http://openai.com/x', 'https://openai.com@evil.example/x', 'https://openai.com:444/x'):
            self.assertEqual(rss.parse_feed(feed(link=link), 'openai')[1], 1)
        self.assertEqual(rss.parse_feed(feed(date='not a date'), 'openai')[1], 1)

    def test_duplicate_entries_and_unsafe_xml(self):
        item = '<item><title>A</title><link>https://openai.com/a</link><pubDate>Sun, 29 Nov 2026 12:00:00 GMT</pubDate></item>'
        records, _ = rss.parse_feed(('<rss><channel>' + item * 2 + '</channel></rss>').encode(), 'openai')
        self.assertEqual(len(records), 1)
        for data in (b'<!DOCTYPE rss [<!ENTITY x "boom">]><rss/>', b'<rss/>'.decode().encode('utf-16'), b'x' * (rss.MAX_BYTES + 1), b'<rss>'):
            with self.subTest(data=data[:30]), self.assertRaises(rss.FeedError):
                rss.parse_feed(data, 'openai')

    def test_fetch_uses_fixed_source_timeout_and_byte_limit(self):
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self, size):
                self.size = size
                return b'x' * size
        response = Response()
        with patch.object(rss.urllib.request, 'build_opener') as build:
            build.return_value.open.return_value = response
            with self.assertRaises(rss.FeedError):
                rss.fetch('openai')
            request = build.return_value.open.call_args.args[0]
            self.assertEqual(request.full_url, rss.SOURCES['openai'][0])
            self.assertEqual(build.return_value.open.call_args.kwargs['timeout'], rss.TIMEOUT)
            self.assertEqual(response.size, rss.MAX_BYTES + 1)
            self.assertIsInstance(build.call_args.args[0], rss.NoRedirect)


if __name__ == '__main__':
    unittest.main()
