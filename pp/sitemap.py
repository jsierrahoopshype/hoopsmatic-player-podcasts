"""sitemap.xml with a <lastmod> that moves only when that page's content does.

data/sitemap-state.json keeps, per URL, the hash of the page's content and the
date it last changed. Each build hashes every page again: an unchanged hash
keeps the old date, a new or changed one gets today's.

What counts as content (rule 2, December 2026):
  - the videos: the ids on the page and in the data file its video list loads;
  - the words and links outside the video cards, the page description included.
What does not, because it moves on every run without anything new to read:
  - every number (views, ranks, day counts, dates, the "updated" stamp);
  - the order of the lists, which follows the views;
  - a video's title (YouTube channels test several on one video);
  - the version of a style, script or data file.
Before that rule the view counts alone moved 371 of 373 dates every day.
"""
import hashlib
import json
import re
from html.parser import HTMLParser
from xml.sax.saxutils import escape

RULE = 2   # raise it when content_hash changes: dates carry over, no page looks new

VOLATILE = re.compile(r"<!--volatile-->.*?<!--/volatile-->", re.S)
NUMBER = re.compile(r"\d[\d.,]*[KMB]?\b")
VIDEO = re.compile(r'(?:watch\?v=|data-play="|/thumbs/(?:v/|big/)?)([\w-]{11})(?![\w-])')
FEED = re.compile(r"/(data/feed-[\w-]+\.json)\?v=")
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class _Words(HTMLParser):
    """The words and links of a page outside scripts, drawings and video cards (class vc...)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.open, self.found = [], set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta" and a.get("name") == "description":
            self.add(a.get("content") or "")
        if tag in VOID:
            return
        skip = tag in ("script", "style", "svg") or any(c.startswith("vc") for c in (a.get("class") or "").split())
        self.open.append((tag, skip or bool(self.open and self.open[-1][1])))
        if tag == "a" and (a.get("href") or "").startswith("/") and not self.open[-1][1]:
            self.found.add(a["href"])

    def handle_endtag(self, tag):
        for i in range(len(self.open) - 1, -1, -1):
            if self.open[i][0] == tag:
                del self.open[i:]
                break

    def handle_data(self, data):
        if not (self.open and self.open[-1][1]):
            self.add(data)

    def add(self, text):
        text = NUMBER.sub("#", " ".join(text.split()))
        if re.search(r"[^\W_]", text):   # a lone arrow or dash is not a word
            self.found.add(text)


def content_hash(html, feeds=None):
    """feeds: {"data/feed-<id>.json": its text}, the lists the pages load."""
    page = VOLATILE.sub("", html)
    videos = set(VIDEO.findall(page))
    for rel in FEED.findall(page):
        if feeds and rel in feeds:
            videos.update(row[0] for row in json.loads(feeds[rel]).get("rows") or [])
    words = _Words()
    words.feed(page)
    words.close()
    return hashlib.sha256(json.dumps([sorted(videos), sorted(words.found)]).encode("utf-8")).hexdigest()


def update_state(state, pages, today, feeds=None):
    """state {url: {"hash", "lastmod", "rule"}}, pages {url: html} -> new state.
    URLs no longer built are dropped. A hash made by an older rule can't be
    compared: that page keeps its date and gets the new hash."""
    new = {}
    for url, html in pages.items():
        h = content_hash(html, feeds)
        old = (state or {}).get(url)
        keep = old and (old.get("hash") == h or old.get("rule", 1) != RULE)
        new[url] = {"hash": h, "lastmod": old["lastmod"] if keep else today, "rule": RULE}
    return new


def render(state):
    rows = []
    for url in sorted(state):
        rows.append("  <url><loc>%s</loc><lastmod>%s</lastmod></url>" % (escape(url), state[url]["lastmod"]))
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(rows) + "\n</urlset>\n")
