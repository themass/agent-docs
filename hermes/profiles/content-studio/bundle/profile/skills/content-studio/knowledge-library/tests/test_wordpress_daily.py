import importlib.util
import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'wordpress_daily.py'
spec = importlib.util.spec_from_file_location('wordpress_daily', SCRIPT)
pipeline = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pipeline)

REPORT = '''# GitHub Trending 日报

📅 2026-11-29（日）| 数据源：[GitHub Trending](https://github.com/trending)

| # | 项目 | 地址 | 今日新增 | 语言 | 分类 | 一句话简介 |
|---|------|------|----------|------|------|------------|
| 1 | acme/tool | https://github.com/acme/tool | +3 | Python | Other | <script>alert(1)</script> |

'''


class Handler(BaseHTTPRequestHandler):
    posts = []
    writes = 0
    lose_response = False

    def log_message(self, *args):
        pass

    def do_GET(self):
        slug = parse_qs(urlsplit(self.path).query)['slug'][0]
        self.reply([p for p in self.posts if p['slug'] == slug])

    def do_POST(self):
        self.__class__.writes += 1
        payload = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        assert payload['status'] == 'draft'
        post = {'id': 42, 'slug': payload['slug'], 'status': 'draft'}
        self.posts.append(post)
        self.__class__.payload = payload
        if self.lose_response:
            self.connection.shutdown(2)
            self.connection.close()
            return
        self.reply(post)

    def reply(self, data):
        raw = json.dumps(data).encode()
        self.send_response(200)
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class PipelineTest(unittest.TestCase):
    def setUp(self):
        Handler.posts = []
        Handler.writes = 0
        Handler.lose_response = False
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / 'state.sqlite'
        self.wp = pipeline.WordPress('http://127.0.0.1:' + str(self.server.server_port), 'user', 'secret')

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.temp.cleanup()

    def run_pipeline(self, report=REPORT):
        return pipeline.run(self.db, self.wp, '2026-11-29', report)

    def test_create_and_duplicate(self):
        self.assertFalse(self.run_pipeline()['duplicate'])
        self.assertTrue(self.run_pipeline()['duplicate'])
        self.assertEqual(Handler.writes, 1)
        self.assertIn('&lt;script&gt;', Handler.payload['content'])
        self.assertNotIn('<script>', Handler.payload['content'])

    def test_lost_response_reconciles_without_create(self):
        Handler.lose_response = True
        with self.assertRaises(pipeline.PipelineError):
            self.run_pipeline()
        self.assertEqual(self.run_pipeline()['post_id'], 42)
        self.assertEqual(Handler.writes, 1)

    def test_unknown_and_empty_lookup_never_retries(self):
        Handler.lose_response = True
        with self.assertRaises(pipeline.PipelineError):
            self.run_pipeline()
        Handler.posts.clear()
        with self.assertRaises(pipeline.PipelineError):
            self.run_pipeline()
        self.assertEqual(Handler.writes, 1)

    def test_bad_source_date_and_rank_rejected(self):
        for report in (REPORT.replace('2026-11-29', '2026-11-28'), REPORT.replace('GitHub Trending 日报', 'GitHub Trending 日报（降级）', 1), REPORT.replace('| 1 |', '| 2 |'), REPORT.replace('https://github.com/acme/tool', 'https://evil.test/x')):
            with self.subTest(report=report), self.assertRaises(pipeline.PipelineError):
                self.run_pipeline(report)
        self.assertEqual(Handler.writes, 0)

    def test_insecure_remote_and_embedded_credentials_rejected(self):
        for url in ('http://example.com', 'https://u:p@example.com'):
            with self.assertRaises(pipeline.PipelineError):
                pipeline.WordPress(url, 'user', 'secret')


if __name__ == '__main__':
    unittest.main()
