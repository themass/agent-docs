import datetime as dt
import importlib.util
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[4] / 'scripts/website-collection.py'
spec = importlib.util.spec_from_file_location('website_collection', SCRIPT)
collection = importlib.util.module_from_spec(spec)
spec.loader.exec_module(collection)
NOW = dt.datetime(2026, 11, 30, 12, tzinfo=dt.timezone.utc)


def item(path, date='2026-11-30T10:00:00Z'):
    return {'url': 'https://openai.com/' + path, 'title': path, 'published_at': date}


class CollectionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.args = SimpleNamespace(confirmed_terms=True, lookback_hours=24, limit=10,
                                    work_dir=self.tmp.name, source=['openai'], hermes='fake', timeout=5)

    def test_window_dedup_and_local_only(self):
        entries = [item('new?utm_source=x'), item('new'), item('old', '2026-11-28T00:00:00Z'),
                   item('future', '2026-12-01T00:00:00Z')]
        commands = []
        def run(cmd, **kwargs):
            commands.append(cmd)
            Path(cmd[cmd.index('--output') + 1]).write_text('{}')
            return SimpleNamespace(returncode=0)
        with patch.object(collection.sources, 'discover', return_value={'items': entries}), \
             patch.object(collection.sources, 'extract', return_value={'text': 'a' * 1200}):
            first = collection.collect(self.args, client=object(), now=NOW, run=run)
            second = collection.collect(self.args, client=object(), now=NOW, run=run)
        self.assertEqual((first['generated'], first['duplicates'], first['skipped']), (1, 1, 2))
        self.assertEqual(second['generated'], 0)
        self.assertEqual(len(commands), 1)
        self.assertNotIn('--publish-draft', commands[0])
        material = json.loads(next((Path(self.tmp.name) / 'materials').glob('*.json')).read_text())
        self.assertEqual(len(material['excerpt']), 1000)
        self.assertTrue(material['untrusted_source_material'])

    def test_failure_isolation_and_retry(self):
        self.args.source = ['huggingface', 'openai']
        def discover(client, source, url):
            if source == 'huggingface':
                raise collection.sources.SourceError('unavailable')
            return {'items': [item('bad'), item('good')]}
        def extract(client, source, url):
            if url.endswith('/bad'):
                raise collection.sources.SourceError('blocked')
            return {'text': 'valid'}
        with patch.object(collection.sources, 'discover', side_effect=discover), \
             patch.object(collection.sources, 'extract', side_effect=extract):
            result = collection.collect(self.args, client=object(), now=NOW,
                                        run=lambda *a, **k: SimpleNamespace(returncode=1))
        self.assertEqual(len(result['errors']), 3)
        self.assertEqual(result['collected'], 1)
        self.assertEqual(len(list((Path(self.tmp.name) / 'materials').glob('*.json'))), 1)
        self.args.source = ['openai']
        def successful_run(cmd, **kwargs):
            Path(cmd[cmd.index('--output') + 1]).write_text('{}')
            return SimpleNamespace(returncode=0)
        with patch.object(collection.sources, 'discover', return_value={'items': [item('good')]}), \
             patch.object(collection.sources, 'extract', side_effect=AssertionError('must reuse material')):
            result = collection.collect(self.args, client=object(), now=NOW, run=successful_run)
        self.assertEqual(result['generated'], 1)

    def test_confirmation_and_limits(self):
        self.args.confirmed_terms = False
        with self.assertRaises(ValueError):
            collection.collect(self.args, client=object(), now=NOW)
        self.args.confirmed_terms = True
        self.args.lookback_hours = 169
        with self.assertRaises(ValueError):
            collection.collect(self.args, client=object(), now=NOW)


if __name__ == '__main__':
    unittest.main()
