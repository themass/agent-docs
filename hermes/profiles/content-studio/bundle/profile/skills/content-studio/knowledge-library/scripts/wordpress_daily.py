#!/usr/bin/env python3
"""Create a review-only WordPress draft from a GitHub Trending daily report."""
import argparse
import base64
import hashlib
import html
import http.client
import json
import os
import re
import sqlite3
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path


class PipelineError(Exception):
    pass


def prepare(text, day):
    date.fromisoformat(day)
    lines = text.splitlines()
    if len(lines) < 3 or lines[0] != '# GitHub Trending 日报' or not lines[2].startswith(f'📅 {day}（') or '数据源：[GitHub Trending](https://github.com/trending)' not in lines[2]:
        raise PipelineError('日报日期或 Trending 来源不匹配')
    try:
        start = lines.index('|---|------|------|----------|------|------|------------|') + 1
    except ValueError:
        raise PipelineError('缺少日报项目表')
    rows = []
    for line in lines[start:]:
        if not line.startswith('| '):
            break
        fields = [x.strip() for x in line.strip('|').split('|')]
        if len(fields) != 7:
            raise PipelineError('项目表格式无效')
        rank, name, url, stars, language, category, description = fields
        if rank != str(len(rows) + 1) or not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', name) or url != 'https://github.com/' + name:
            raise PipelineError('项目排名或链接无效')
        rows.append((rank, name, url, stars, language, description))
    if not rows or len({r[1].lower() for r in rows}) != len(rows):
        raise PipelineError('项目为空或重复')
    esc = html.escape
    body = f'<p>数据来源：<a href="https://github.com/trending">GitHub Trending</a>，日报日期：{esc(day)}。页面顺序仅反映采集时的榜单；请编辑核验。</p><ol>'
    for _, name, url, stars, language, description in rows:
        body += f'<li><a href="{esc(url, quote=True)}">{esc(name)}</a>：{esc(description)}（语言：{esc(language)}；当日新增 Star：{esc(stars)}）</li>'
    return body + '</ol>'


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class WordPress:
    def __init__(self, base, user, password):
        parts = urllib.parse.urlsplit(base)
        if (parts.scheme != 'https' and not (parts.scheme == 'http' and parts.hostname in ('127.0.0.1', '::1', 'localhost'))) or not parts.hostname or parts.username or parts.password or parts.query or parts.fragment:
            raise PipelineError('WordPress 地址必须使用 HTTPS（本机测试可用 HTTP）')
        self.endpoint = base.rstrip('/') + '/wp-json/wp/v2/posts'
        self.auth = 'Basic ' + base64.b64encode((user + ':' + password).encode()).decode()
        self.opener = urllib.request.build_opener(NoRedirect())

    def request(self, method, url, payload=None):
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={'Authorization': self.auth, 'Content-Type': 'application/json', 'Accept': 'application/json'})
        try:
            with self.opener.open(req, timeout=15) as response:
                return json.load(response)
        except (OSError, ValueError, http.client.HTTPException) as exc:
            raise PipelineError('WordPress 请求失败或响应无效') from exc

    def find(self, slug):
        query = urllib.parse.urlencode({'slug': slug, 'status': 'any', 'context': 'edit', 'per_page': 100})
        result = self.request('GET', self.endpoint + '?' + query)
        if not isinstance(result, list):
            raise PipelineError('WordPress 查询响应无效')
        return [p for p in result if isinstance(p, dict) and p.get('slug') == slug]

    def create_draft(self, slug, title, body):
        return self.request('POST', self.endpoint, {'slug': slug, 'title': title, 'content': body, 'status': 'draft'})

    def create(self, slug, day, body):
        return self.create_draft(slug, f'GitHub Trending 日报 {day}', body)


def distribute(db_path, wp, slug, content, create):
    """Persist uncertainty before a write and reconcile by slug on subsequent runs."""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    db = sqlite3.connect(str(db_path), timeout=10, isolation_level=None)
    os.chmod(db_path, 0o600)
    try:
        db.execute('CREATE TABLE IF NOT EXISTS drafts (site TEXT NOT NULL, slug TEXT NOT NULL, state TEXT NOT NULL, post_id INTEGER, content_hash TEXT NOT NULL, PRIMARY KEY(site, slug))')
        db.execute('BEGIN IMMEDIATE')
        row = db.execute('SELECT state, post_id, content_hash FROM drafts WHERE site=? AND slug=?', (wp.endpoint, slug)).fetchone()
        if row and row[2] != hashlib.sha256(content.encode()).hexdigest():
            raise PipelineError('同一标识对应不同内容，需人工核对')
        if row and row[0] == 'created':
            db.execute('COMMIT')
            return {'state': 'created', 'post_id': row[1], 'duplicate': True}
        matches = wp.find(slug)
        if len(matches) > 1:
            raise PipelineError('远端存在多个匹配项，需人工核对')
        if matches:
            post = matches[0]
            if post.get('status') != 'draft' or type(post.get('id')) is not int or post['id'] <= 0:
                raise PipelineError('远端匹配项状态或 ID 异常，需人工核对')
            db.execute('INSERT OR REPLACE INTO drafts VALUES (?, ?, ?, ?, ?)', (wp.endpoint, slug, 'created', post['id'], hashlib.sha256(content.encode()).hexdigest()))
            db.execute('COMMIT')
            return {'state': 'created', 'post_id': post['id'], 'duplicate': True}
        if row:
            db.execute('COMMIT')
            raise PipelineError('创建结果未知且未查到草稿；禁止自动重试，请人工核对')
        db.execute('INSERT INTO drafts VALUES (?, ?, ?, NULL, ?)', (wp.endpoint, slug, 'unknown', hashlib.sha256(content.encode()).hexdigest()))
        db.execute('COMMIT')
        # Commit the uncertain state before any write; a crash or timeout cannot cause a blind retry.
        post = create()
        if not isinstance(post, dict) or post.get('status') != 'draft' or post.get('slug') != slug or type(post.get('id')) is not int or post['id'] <= 0:
            raise PipelineError('创建响应无法确认草稿；需人工核对')
        db.execute('UPDATE drafts SET state=?, post_id=? WHERE site=? AND slug=?', ('created', post['id'], wp.endpoint, slug))
        return {'state': 'created', 'post_id': post['id'], 'duplicate': False}
    finally:
        db.close()


def run(db_path, wp, day, text):
    body = prepare(text, day)
    key = hashlib.sha256(('github-trending-daily:' + day).encode()).hexdigest()[:24]
    slug = 'hermes-github-daily-' + key
    return distribute(db_path, wp, slug, text, lambda: wp.create(slug, day, body))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', required=True)
    parser.add_argument('--date', required=True)
    parser.add_argument('--state-db', required=True)
    args = parser.parse_args()
    try:
        wp = WordPress(os.environ['CONTENT_STUDIO_WP_URL'], os.environ['CONTENT_STUDIO_WP_USER'], os.environ['CONTENT_STUDIO_WP_APP_PASSWORD'])
        result = run(args.state_db, wp, args.date, Path(args.report).read_text(encoding='utf-8'))
        print(json.dumps(result))
    except (KeyError, OSError, ValueError, sqlite3.Error, PipelineError) as exc:
        # Never emit server responses, credentials, or report contents.
        print(json.dumps({'state': 'failed', 'error': str(exc) if isinstance(exc, PipelineError) else '配置、输入或状态库错误'}, ensure_ascii=False), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
