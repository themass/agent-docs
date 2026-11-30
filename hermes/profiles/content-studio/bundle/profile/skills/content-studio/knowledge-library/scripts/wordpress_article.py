#!/usr/bin/env python3
"""Validate a structured Chinese article, optionally distributing a review-only draft."""
import argparse
import hashlib
import html
import json
import os
import re
import sqlite3
import sys
from pathlib import Path
from urllib.parse import urlsplit

from wordpress_daily import PipelineError, WordPress, distribute


def fail(message):
    raise PipelineError(message)


def fields(value, expected):
    if not isinstance(value, dict) or set(value) != set(expected):
        fail('文章字段不符合结构要求')


def text(value, limit, chinese=False):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        fail('文本为空或超过长度限制')
    if any(ord(c) < 32 and c not in '\n\t' for c in value):
        fail('文本包含无效控制字符')
    if chinese and not re.search(r'[㐀-鿿]', value):
        fail('标题及正文须包含中文')
    return value.strip()


def prepare(article):
    fields(article, ('id', 'title', 'body', 'sources'))
    identity = article['id']
    if not isinstance(identity, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,127}', identity):
        fail('文章 id 无效')
    title = text(article['title'], 200, True)
    if not isinstance(article['body'], list) or not 1 <= len(article['body']) <= 200:
        fail('正文必须是非空区块数组')
    blocks = []
    paragraphs = 0
    for block in article['body']:
        fields(block, ('type', 'text'))
        if block['type'] not in ('paragraph', 'heading'):
            fail('正文区块类型无效')
        value = text(block['text'], 10000, True)
        tag = 'p' if block['type'] == 'paragraph' else 'h2'
        paragraphs += block['type'] == 'paragraph'
        blocks.append(f'<{tag}>{html.escape(value).replace(chr(10), "<br>")}</{tag}>')
    if not paragraphs:
        fail('正文至少需要一个段落')
    sources = article['sources']
    if not isinstance(sources, list) or not 1 <= len(sources) <= 50:
        fail('必须提供一手来源')
    links = []
    seen = set()
    for source in sources:
        fields(source, ('title', 'url', 'primary'))
        name = text(source['title'], 300)
        url = source['url']
        if source['primary'] is not True or not isinstance(url, str) or len(url) > 2048 or any(ord(c) <= 32 or ord(c) == 127 for c in url) or '\\' in url:
            fail('一手来源声明或链接无效')
        try:
            parts = urlsplit(url)
            port = parts.port
            if parts.scheme != 'https' or not parts.hostname or parts.username is not None or parts.password is not None or port not in (None, 443):
                fail('来源必须是无凭据的 HTTPS 链接')
        except ValueError:
            fail('来源链接无效')
        if url in seen:
            fail('来源重复')
        seen.add(url)
        links.append(f'<li><a href="{html.escape(url, quote=True)}" rel="noopener noreferrer">{html.escape(name)}</a></li>')
    body = ''.join(blocks) + '<h2>来源</h2><ul>' + ''.join(links) + '</ul>'
    return identity, title, body


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            fail('JSON 包含重复字段')
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True)
    parser.add_argument('--publish-draft', action='store_true')
    parser.add_argument('--state-db')
    args = parser.parse_args()
    try:
        if args.publish_draft and not args.state_db:
            fail('分发草稿必须指定 --state-db')
        article = json.loads(Path(args.input).read_text(encoding='utf-8'), object_pairs_hook=unique_object)
        identity, title, body = prepare(article)
        if not args.publish_draft:
            result = {'state': 'validated'}
        else:
            wp = WordPress(os.environ['CONTENT_STUDIO_WP_URL'], os.environ['CONTENT_STUDIO_WP_USER'], os.environ['CONTENT_STUDIO_WP_APP_PASSWORD'])
            slug = 'hermes-article-' + hashlib.sha256(identity.encode()).hexdigest()[:24]
            content = json.dumps(article, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
            result = distribute(args.state_db, wp, slug, content, lambda: wp.create_draft(slug, title, body))
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except (KeyError, OSError, ValueError, sqlite3.Error, PipelineError, RecursionError) as exc:
        print(json.dumps({'state': 'failed', 'error': str(exc) if isinstance(exc, PipelineError) else '配置、输入或状态库错误'}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
