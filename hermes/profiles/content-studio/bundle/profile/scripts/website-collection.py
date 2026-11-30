#!/usr/bin/env python3
"""Collect recent approved official-feed articles and run the editor locally.

Example: content-studio.sh website-collect --confirmed-terms --source openai
All output stays local; no WordPress delivery is requested.
"""
import argparse
import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

PROFILE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROFILE / 'skills/content-studio/knowledge-library/scripts'))
import content_sources as sources
import official_ai_rss as rss

EDITOR = PROFILE / 'scripts/website-editor-run.py'


def collect(args, client=None, now=None, run=subprocess.run):
    if not args.confirmed_terms:
        raise ValueError('source and terms must be reviewed; pass --confirmed-terms')
    if not 1 <= args.lookback_hours <= 168 or not 1 <= args.limit <= 50:
        raise ValueError('lookback must be 1..168 hours and limit 1..50')
    root = Path(args.work_dir)
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    for name in ('materials', 'articles'):
        (root / name).mkdir(mode=0o700, exist_ok=True)
    client = client or sources.Client()
    now = now or dt.datetime.now(dt.timezone.utc)
    result = {'collected': 0, 'generated': 0, 'duplicates': 0, 'skipped': 0, 'rejected': 0, 'errors': []}
    seen = set()
    with (root / '.collection.lock').open('a') as lock:
        os.chmod(root / '.collection.lock', 0o600)
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError('another collection is active') from exc
        candidates = []
        for source in dict.fromkeys(args.source):
            try:
                feed = sources.discover(client, source, rss.SOURCES[source][0])
                result['rejected'] += feed.get('rejected', 0)
                for item in feed['items']:
                    published = dt.datetime.fromisoformat(item['published_at'].replace('Z', '+00:00'))
                    if not now - dt.timedelta(hours=args.lookback_hours) <= published <= now:
                        result['skipped'] += 1
                        continue
                    url = rss.canonical_link(item['url'], source)
                    if (source, url) in seen:
                        result['duplicates'] += 1
                        continue
                    seen.add((source, url))
                    candidates.append((published, source, url, item))
            except (sources.SourceError, rss.FeedError, ValueError, KeyError) as exc:
                result['errors'].append({'source': source, 'stage': 'discover', 'error': str(exc)})
        candidates.sort(key=lambda item: item[0], reverse=True)
        attempted = 0
        for _, source, url, item in candidates:
            article_id = 'web-' + hashlib.sha256((source + '\n' + url).encode()).hexdigest()[:32]
            material = root / 'materials' / (article_id + '.json')
            article = root / 'articles' / (article_id + '.json')
            if article.exists():
                result['duplicates'] += 1
                continue
            if attempted >= args.limit:
                result['skipped'] += 1
                continue
            attempted += 1
            try:
                if not material.exists():
                    extracted = sources.extract(client, source, url)
                    # Short excerpt only; preserve provenance and treat all fields as untrusted.
                    data = {'untrusted_source_material': True, 'source': source, 'url': url,
                            'published_at': item['published_at'], 'title': item['title'],
                            'excerpt': extracted['text'][:1000]}
                    fd, temporary = tempfile.mkstemp(dir=material.parent, prefix='.material-')
                    try:
                        with os.fdopen(fd, 'w', encoding='utf-8') as out:
                            json.dump(data, out, ensure_ascii=False)
                        os.link(temporary, material)
                    finally:
                        os.unlink(temporary)
                    result['collected'] += 1
                cmd = [sys.executable, str(EDITOR), '--material', str(material), '--article-id', article_id,
                       '--output', str(article), '--hermes', args.hermes, '--timeout', str(args.timeout)]
                completed = run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=args.timeout + 40)
                if completed.returncode or not article.is_file():
                    raise ValueError('editor failed or produced no article; material retained for retry')
                result['generated'] += 1
            except (sources.SourceError, OSError, ValueError, subprocess.SubprocessError) as exc:
                result['errors'].append({'source': source, 'url': url, 'stage': 'article', 'error': str(exc)})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', action='append', required=True, choices=sorted(rss.SOURCES))
    parser.add_argument('--confirmed-terms', action='store_true')
    parser.add_argument('--work-dir', default=str(PROFILE / 'state/website-editorial'))
    parser.add_argument('--lookback-hours', type=int, default=24)
    parser.add_argument('--limit', type=int, default=10)
    parser.add_argument('--hermes', default=os.environ.get('HERMES_BIN', 'hermes'))
    parser.add_argument('--timeout', type=int, default=300)
    args = parser.parse_args()
    try:
        if not 1 <= args.timeout <= 1800:
            raise ValueError('invalid timeout')
        result = collect(args)
        print(json.dumps(result, ensure_ascii=False))
        return 1 if result['errors'] or result['rejected'] else 0
    except (OSError, ValueError) as exc:
        print(json.dumps({'state': 'failed', 'error': str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
