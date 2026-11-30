import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import wordpress_article as article
from test_wordpress_daily import Handler, PipelineTest

SCRIPT = Path(article.__file__)
ARTICLE = {'id': 'article-1', 'title': '中文标题', 'body': [{'type': 'paragraph', 'text': '正文<script>alert(1)</script>'}], 'sources': [{'title': '官方来源', 'url': 'https://example.com/a?x=1&y=2', 'primary': True}]}


class ArticleTest(unittest.TestCase):
    def test_escape_and_validation(self):
        _, _, body = article.prepare(ARTICLE)
        self.assertIn('&lt;script&gt;', body)
        self.assertIn('x=1&amp;y=2', body)
        for change in (
            lambda a: a.update(title='English'),
            lambda a: a.update(extra=True),
            lambda a: a['body'][0].update(type='html'),
            lambda a: a['sources'][0].update(primary=False),
            lambda a: a['sources'][0].update(url='https://good.test@evil.test/'),
            lambda a: a['sources'][0].update(url='javascript:alert(1)'),
            lambda a: a.update(sources=[]),
        ):
            invalid = copy.deepcopy(ARTICLE)
            change(invalid)
            with self.subTest(invalid=invalid), self.assertRaises(article.PipelineError):
                article.prepare(invalid)

    def test_cli_validation_requires_no_credentials(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'article.json'
            path.write_text(json.dumps(ARTICLE, ensure_ascii=False), encoding='utf-8')
            env = {k: v for k, v in os.environ.items() if not k.startswith('CONTENT_STUDIO_WP_')}
            result = subprocess.run([sys.executable, str(SCRIPT), '--input', str(path)], env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)['state'], 'validated')
            result = subprocess.run([sys.executable, str(SCRIPT), '--input', str(path), '--publish-draft'], env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            path.write_text('{"id":"x","id":"y"}', encoding='utf-8')
            result = subprocess.run([sys.executable, str(SCRIPT), '--input', str(path)], env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)


class DistributionTest(PipelineTest):
    def run_article(self, value=ARTICLE):
        identity, title, body = article.prepare(value)
        slug = 'hermes-article-' + article.hashlib.sha256(identity.encode()).hexdigest()[:24]
        content = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
        return article.distribute(self.db, self.wp, slug, content, lambda: self.wp.create_draft(slug, title, body))

    def test_article_duplicate_and_changed_content(self):
        self.assertFalse(self.run_article()['duplicate'])
        self.assertTrue(self.run_article()['duplicate'])
        changed = copy.deepcopy(ARTICLE)
        changed['title'] = '另一个中文标题'
        with self.assertRaises(article.PipelineError):
            self.run_article(changed)
        self.assertEqual(Handler.writes, 1)
        self.assertEqual(Handler.payload['status'], 'draft')

    def test_article_lost_response_and_unknown(self):
        Handler.lose_response = True
        with self.assertRaises(self.wp.request.__globals__['PipelineError']):
            self.run_article()
        Handler.posts.clear()
        with self.assertRaises(article.PipelineError):
            self.run_article()
        self.assertEqual(Handler.writes, 1)


if __name__ == '__main__':
    unittest.main()
