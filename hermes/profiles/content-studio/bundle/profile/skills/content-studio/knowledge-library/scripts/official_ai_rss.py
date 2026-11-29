#!/usr/bin/env python3
"""Discover metadata from explicitly selected official AI feeds; no article fetch."""
import argparse
import datetime as dt
import email.utils
import json
import os
import re
import sqlite3
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

SOURCES = {
    'openai': ('https://openai.com/news/rss.xml', {'openai.com', 'www.openai.com'}),
    'huggingface': ('https://huggingface.co/blog/feed.xml', {'huggingface.co', 'www.huggingface.co'}),
}
MAX_BYTES = 1024 * 1024
TIMEOUT = 15
ATOM = '{http://www.w3.org/2005/Atom}'


class FeedError(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch(source):
    url = SOURCES[source][0]
    request = urllib.request.Request(url, headers={'User-Agent': 'hermes-content-studio/1.0', 'Accept': 'application/rss+xml, application/atom+xml, application/xml, text/xml'})
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=TIMEOUT) as response:
            data = response.read(MAX_BYTES + 1)
    except (OSError, ValueError) as exc:
        raise FeedError('feed request failed') from exc
    if len(data) > MAX_BYTES:
        raise FeedError('feed exceeds size limit')
    return data


def canonical_link(value, source):
    try:
        p = urllib.parse.urlsplit(value.strip())
        if p.scheme.lower() != 'https' or p.hostname not in SOURCES[source][1] or p.username or p.password or p.port not in (None, 443):
            raise ValueError()
        query = urllib.parse.parse_qsl(p.query, keep_blank_values=True, max_num_fields=100)
        query = [(k, v) for k, v in query if not k.lower().startswith('utm_') and k.lower() not in ('fbclid', 'gclid')]
        host = p.hostname.removeprefix('www.')
        return urllib.parse.urlunsplit(('https', host, p.path or '/', urllib.parse.urlencode(sorted(query)), ''))
    except (ValueError, AttributeError):
        raise FeedError('invalid article link')


def parse_date(value):
    try:
        try:
            parsed = dt.datetime.fromisoformat(value.strip().replace('Z', '+00:00'))
        except ValueError:
            parsed = email.utils.parsedate_to_datetime(value.strip())
        if parsed is None or parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError()
        return parsed.astimezone(dt.timezone.utc).isoformat().replace('+00:00', 'Z')
    except (ValueError, TypeError, OverflowError):
        raise FeedError('invalid publication date')


def parse_feed(data, source):
    if len(data) > MAX_BYTES:
        raise FeedError('unsafe or oversized XML')
    try:
        text = data.decode('utf-8-sig')
        if '\x00' in text or re.search(r'<!\s*(DOCTYPE|ENTITY)\b', text, re.I):
            raise FeedError('unsafe XML')
        root = ET.fromstring(text)
    except (UnicodeError, ET.ParseError) as exc:
        raise FeedError('invalid XML') from exc
    if root.tag == 'rss':
        entries = root.findall('./channel/item')
        def fields(item):
            return item.findtext('title'), item.findtext('link'), item.findtext('pubDate')
    elif root.tag == ATOM + 'feed':
        entries = root.findall(ATOM + 'entry')
        def fields(item):
            link = next((e.get('href') for e in item.findall(ATOM + 'link') if e.get('rel', 'alternate') == 'alternate' and e.get('href')), None)
            return item.findtext(ATOM + 'title'), link, item.findtext(ATOM + 'published') or item.findtext(ATOM + 'updated')
    else:
        raise FeedError('unsupported feed format')
    results = {}
    rejected = 0
    for item in entries:
        title, link, published = fields(item)
        try:
            if not title or not link or not published or len(title) > 1000 or len(link) > 4096:
                raise FeedError('missing or oversized metadata')
            record = {'source': source, 'url': canonical_link(link, source), 'title': ' '.join(title.split()), 'published_at': parse_date(published)}
            if not record['title']:
                raise FeedError('empty title')
            results.setdefault(record['url'], record)
        except FeedError:
            rejected += 1
    return list(results.values()), rejected


def discover(source, db_path, data=None):
    records, rejected = parse_feed(fetch(source) if data is None else data, source)
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    db = sqlite3.connect(str(path))
    os.chmod(path, 0o600)
    now = dt.datetime.now(dt.timezone.utc).isoformat().replace('+00:00', 'Z')
    counts = {'new': 0, 'updated': 0, 'duplicate': 0, 'rejected': rejected}
    try:
        db.execute('CREATE TABLE IF NOT EXISTS items (source TEXT NOT NULL, url TEXT NOT NULL, title TEXT NOT NULL, published_at TEXT NOT NULL, first_seen TEXT NOT NULL, last_seen TEXT NOT NULL, PRIMARY KEY(source, url))')
        with db:
            for record in records:
                row = db.execute('SELECT title, published_at FROM items WHERE source=? AND url=?', (source, record['url'])).fetchone()
                state = 'new' if row is None else ('duplicate' if row == (record['title'], record['published_at']) else 'updated')
                counts[state] += 1
                db.execute('INSERT INTO items VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(source, url) DO UPDATE SET title=excluded.title, published_at=excluded.published_at, last_seen=excluded.last_seen', (source, record['url'], record['title'], record['published_at'], now, now))
    finally:
        db.close()
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, choices=sorted(SOURCES))
    parser.add_argument('--state-db', required=True)
    args = parser.parse_args()
    try:
        counts = discover(args.source, args.state_db)
    except (FeedError, OSError, sqlite3.Error):
        print(json.dumps({'source': args.source, 'state': 'failed'}), file=sys.stderr)
        return 1
    print(json.dumps({'source': args.source, 'state': 'discovered', **counts}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
