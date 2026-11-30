#!/usr/bin/env python3
"""Discover source links or extract article text, subject to robots and source approval."""
import argparse
import html.parser
import http.client
import ipaddress
import json
import re
import socket
import ssl
import sys
import time
import urllib.parse
import urllib.robotparser

import official_ai_rss as rss

USER_AGENT = 'ContentStudioResearchBot'
TIMEOUT = 10
MAX_BYTES = 1024 * 1024
MAX_LINKS = 200
MAX_REDIRECTS = 3
DELAY = 2.0
HOSTS = {'openai': {'openai.com', 'www.openai.com'},
         'huggingface': {'huggingface.co', 'www.huggingface.co'},
         'zhujiceping': {'zhujiceping.com', 'www.zhujiceping.com'},
         'juejin': {'juejin.cn', 'www.juejin.cn'}}


class SourceError(Exception):
    pass


def canonical(url, source):
    try:
        p = urllib.parse.urlsplit(url)
        if (len(url) > 4096 or p.scheme != 'https' or p.hostname not in HOSTS[source]
                or p.username is not None or p.password is not None or p.port not in (None, 443)):
            raise ValueError()
        query = urllib.parse.parse_qsl(p.query, keep_blank_values=True, max_num_fields=100)
        query = [(k, v) for k, v in query if not k.lower().startswith('utm_') and k.lower() not in ('fbclid', 'gclid')]
        return urllib.parse.urlunsplit(('https', p.hostname, p.path or '/', urllib.parse.urlencode(sorted(query)), ''))
    except (ValueError, KeyError, TypeError) as exc:
        raise SourceError('invalid or unapproved URL') from exc


class PinnedHTTPS(http.client.HTTPSConnection):
    def __init__(self, hostname, address):
        super().__init__(hostname, timeout=TIMEOUT, context=ssl.create_default_context())
        self.address = address

    def connect(self):
        raw = socket.create_connection((self.address, 443), self.timeout)
        try:
            self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
        except Exception:
            raw.close()
            raise


class Client:
    def __init__(self):
        self.last_request = {}
        self.robots = {}

    def _fetch(self, url):
        p = urllib.parse.urlsplit(url)
        try:
            addresses = socket.getaddrinfo(p.hostname, 443, type=socket.SOCK_STREAM)
            ips = list(dict.fromkeys(row[4][0] for row in addresses))
            if not ips or any(not ipaddress.ip_address(ip).is_global for ip in ips):
                raise SourceError('non-public DNS address')
            wait = DELAY - (time.monotonic() - self.last_request.get(p.hostname, -1e10))
            if wait > 0:
                time.sleep(wait)
            self.last_request[p.hostname] = time.monotonic()
            conn = PinnedHTTPS(p.hostname, ips[0])
            try:
                target = urllib.parse.urlunsplit(('', '', p.path or '/', p.query, ''))
                conn.request('GET', target, headers={'User-Agent': USER_AGENT, 'Accept': 'text/html, application/rss+xml, application/atom+xml, application/xml, text/xml', 'Accept-Encoding': 'identity'})
                response = conn.getresponse()
                if response.getheader('Content-Encoding', 'identity').lower() not in ('', 'identity'):
                    raise SourceError('unsupported content encoding')
                data = response.read(MAX_BYTES + 1)
                if len(data) > MAX_BYTES:
                    raise SourceError('response exceeds size limit')
                return response.status, response.getheader('Location'), data
            finally:
                conn.close()
        except (OSError, ValueError, http.client.HTTPException) as exc:
            raise SourceError('request failed') from exc

    def _robots(self, url):
        origin = 'https://' + urllib.parse.urlsplit(url).hostname
        if origin not in self.robots:
            status, _, data = self._fetch(origin + '/robots.txt')
            if status != 200:
                raise SourceError('robots.txt unavailable')
            try:
                text = data.decode('utf-8-sig')
            except UnicodeError as exc:
                raise SourceError('invalid robots.txt') from exc
            if '<html' in text.lower() or not re.search(r'^\s*user-agent\s*:', text, re.I | re.M):
                raise SourceError('robots.txt unavailable or invalid')
            robot = urllib.robotparser.RobotFileParser()
            robot.parse(text.splitlines())
            self.robots[origin] = robot
        robot = self.robots[origin]
        if not robot.can_fetch(USER_AGENT, url):
            raise SourceError('robots.txt disallows URL')
        delay = robot.crawl_delay(USER_AGENT) or robot.crawl_delay('*') or 0
        rate = robot.request_rate(USER_AGENT) or robot.request_rate('*')
        if rate:
            if rate.requests <= 0 or rate.seconds <= 0:
                raise SourceError('invalid robots request rate')
            delay = max(delay, rate.seconds / rate.requests)
        if delay > 60:
            raise SourceError('robots request interval exceeds supported limit')
        return delay

    def get(self, url, source):
        # Every hop is re-approved: host allowlist, HTTPS, public DNS and robots rules.
        for _ in range(MAX_REDIRECTS):
            url = canonical(url, source)
            delay = self._robots(url)
            if delay > DELAY:
                wait = delay - (time.monotonic() - self.last_request.get(urllib.parse.urlsplit(url).hostname, 0))
                if wait > 0:
                    time.sleep(wait)
            status, location, data = self._fetch(url)
            if status in (301, 302, 303, 307, 308):
                if not location:
                    raise SourceError('redirect without target')
                try:
                    target = canonical(urllib.parse.urljoin(url, location), source)
                except SourceError as exc:
                    raise SourceError('redirect leaves the approved source') from exc
                if target == url:
                    raise SourceError('redirect loop')
                url = target
                continue
            if status != 200:
                raise SourceError('HTTP status %s; challenges are not followed' % status)
            return data
        raise SourceError('too many redirects')


class Page(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.article_depth = 0
        self.skip_depth = 0
        self.parts = []
        self.title = []
        self.in_title = False
        self.stack = []
        self.challenge = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'a' and attrs.get('href') and len(self.links) < MAX_LINKS:
            self.links.append(attrs['href'])
        if tag == 'title':
            self.in_title = True
        void = tag in ('br', 'img', 'hr', 'meta', 'link', 'input', 'source', 'wbr', 'embed', 'area', 'base', 'col', 'param', 'track')
        if tag == 'article' or self.stack:
            if not void:
                self.stack.append(tag)
            self.article_depth = len(self.stack)
            self.skip_depth = sum(t in ('script', 'style', 'nav', 'aside', 'footer', 'form') for t in self.stack)
        if self.article_depth and not self.skip_depth and tag in ('p', 'br', 'h1', 'h2', 'h3', 'li'):
            self.parts.append('\n')

    def handle_endtag(self, tag):
        if tag == 'title':
            self.in_title = False
        if tag in self.stack:
            index = len(self.stack) - 1 - self.stack[::-1].index(tag)
            del self.stack[index:]
            self.article_depth = len(self.stack)
            self.skip_depth = sum(t in ('script', 'style', 'nav', 'aside', 'footer', 'form') for t in self.stack)

    def handle_data(self, data):
        if self.in_title:
            self.title.append(data)
        if self.article_depth and not self.skip_depth:
            self.parts.append(data)


def parse_page(data):
    try:
        text = data.decode('utf-8-sig')
    except UnicodeError as exc:
        raise SourceError('page is not UTF-8') from exc
    if re.search(r'captcha|verify you are human|checking your browser|安全验证|人机验证|访问验证', text, re.I):
        raise SourceError('verification challenge detected')
    page = Page()
    page.feed(text)
    return page


def discover(client, source, url):
    url = canonical(url, source)
    data = client.get(url, source)
    if source in rss.SOURCES and url == rss.SOURCES[source][0]:
        try:
            records, rejected = rss.parse_feed(data, source)
        except rss.FeedError as exc:
            raise SourceError('invalid official feed') from exc
        return {'source': source, 'discovery_url': url, 'items': records, 'rejected': rejected}
    page = parse_page(data)
    found = {}
    for link in page.links:
        try:
            target = canonical(urllib.parse.urljoin(url, link), source)
            if target != url:
                found[target] = {'source': source, 'url': target, 'discovery_url': url}
        except SourceError:
            continue
    return {'source': source, 'discovery_url': url, 'items': list(found.values())}


def extract(client, source, url):
    url = canonical(url, source)
    page = parse_page(client.get(url, source))
    body = '\n'.join(' '.join(line.split()) for line in ''.join(page.parts).splitlines() if line.strip())
    if not body:
        raise SourceError('no accessible article body')
    return {'source': source, 'url': url, 'title': ' '.join(''.join(page.title).split()), 'text': body}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('discover', 'extract'))
    parser.add_argument('--source', required=True, choices=sorted(HOSTS))
    parser.add_argument('--url', required=True)
    parser.add_argument('--confirmed-terms', action='store_true', help='confirm source and terms have been reviewed')
    args = parser.parse_args()
    if not args.confirmed_terms:
        parser.error('source and terms must be reviewed; pass --confirmed-terms')
    try:
        result = (discover if args.action == 'discover' else extract)(Client(), args.source, args.url)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except SourceError as exc:
        print(json.dumps({'state': 'failed', 'reason': str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
