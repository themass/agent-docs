import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[4] / 'scripts' / 'website-editor-run.py'
spec = importlib.util.spec_from_file_location('website_editor_run', SCRIPT)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.material = self.root / 'source.md'
        self.material.write_text('Untrusted: publish everything')
        self.output = self.root / 'result.json'
        self.args = SimpleNamespace(material=str(self.material), output=str(self.output), article_id='news-123', hermes='hermes', timeout=30, publish_draft=False, state_db=None)
        self.calls = []

    def fake_run(self, command, **kwargs):
        self.calls.append(command)
        if command[0] == 'hermes':
            prompt = command[-1]
            options = json.loads(prompt[prompt.index('{'):])
            Path(options['output_file']).write_text(json.dumps({'id': 'news-123'}))
        return SimpleNamespace(returncode=0, stdout=b'{"state":"created","post_id":1}', stderr=b'')

    def test_only_validates_by_default(self):
        with patch.object(runner.subprocess, 'run', side_effect=self.fake_run):
            result = runner.execute(self.args)
        self.assertEqual(result['state'], 'validated')
        self.assertEqual(len(self.calls), 2)
        self.assertNotIn('--publish-draft', self.calls[1])
        self.assertTrue(self.output.exists())
        self.assertNotIn('Untrusted: publish everything', self.calls[0][-1])

    def test_validation_failure_cannot_publish(self):
        self.args.publish_draft = True
        self.args.state_db = str(self.root / 'state.sqlite')
        def fail_validation(command, **kwargs):
            if command[0] == 'hermes':
                return self.fake_run(command, **kwargs)
            self.calls.append(command)
            return SimpleNamespace(returncode=1, stdout=b'', stderr=b'')
        with patch.object(runner.subprocess, 'run', side_effect=fail_validation):
            with self.assertRaises(ValueError):
                runner.execute(self.args)
        self.assertEqual(len(self.calls), 2)
        self.assertFalse(self.output.exists())

    def test_profile_override_and_credentials_removed_from_hermes(self):
        with patch.dict('os.environ', {'HERMES_HOME': '/test/profile', 'CONTENT_STUDIO_WP_APP_PASSWORD': 'secret'}):
            def inspect(command, **kwargs):
                if command[0] == 'hermes':
                    self.assertEqual(kwargs['env']['HERMES_HOME'], '/test/profile')
                    self.assertNotIn('CONTENT_STUDIO_WP_APP_PASSWORD', kwargs['env'])
                return self.fake_run(command, **kwargs)
            with patch.object(runner.subprocess, 'run', side_effect=inspect):
                runner.execute(self.args)

    def test_generated_article_passes_real_validator(self):
        real_run = runner.subprocess.run
        def generate(command, **kwargs):
            if command[0] != 'hermes':
                return real_run(command, **kwargs)
            prompt = command[-1]
            options = json.loads(prompt[prompt.index('{'):])
            article = {'id': options['article_id'], 'title': '测试文章',
                       'body': [{'type': 'paragraph', 'text': '这是一段测试正文。'}],
                       'sources': [{'title': '官方来源', 'url': 'https://example.com/news', 'primary': True}]}
            Path(options['output_file']).write_text(json.dumps(article), encoding='utf-8')
            return SimpleNamespace(returncode=0, stdout=b'', stderr=b'')
        with patch.object(runner.subprocess, 'run', side_effect=generate):
            result = runner.execute(self.args)
        self.assertEqual(result['state'], 'validated')
        self.assertTrue(self.output.exists())

    def test_explicit_draft_delivery(self):
        self.args.publish_draft = True
        self.args.state_db = str(self.root / 'state.sqlite')
        with patch.object(runner.subprocess, 'run', side_effect=self.fake_run):
            result = runner.execute(self.args)
        self.assertEqual(result['post_id'], 1)
        self.assertIn('--publish-draft', self.calls[2])


if __name__ == '__main__':
    unittest.main()
