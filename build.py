#!/usr/bin/env python3
"""Build blog.dongheena.com from Markdown files in content/posts/."""
from __future__ import annotations

import html
import re
import shutil
from dataclasses import dataclass
from datetime import date, datetime, timezone
from email.utils import format_datetime
from pathlib import Path

import bleach
import markdown
import yaml

ROOT = Path(__file__).parent
CONTENT = ROOT / "content" / "posts"
DIST = ROOT / "dist"
SITE_URL = "https://blog.dongheena.com"
SITE_TITLE = "Donghee Na"

COPY = {
    "en": {
        "home": "/", "posts": "/posts/", "rss": "/rss.xml",
        "other": "한국어", "other_home": "/ko/",
        "tagline": "Open source and compiler hacker, writing about software engineering.",
        "latest": "Writing", "archive": "Archive", "read_other": "한국어로 읽기",
    },
    "ko": {
        "home": "/ko/", "posts": "/ko/posts/", "rss": "/ko/rss.xml",
        "other": "English", "other_home": "/",
        "tagline": "오픈소스 개발자이자 컴파일러 해커. 소프트웨어 엔지니어링과 업계의 이야기를 적는 곳.",
        "latest": "글", "archive": "아카이브", "read_other": "Read in English",
    },
}


@dataclass
class Post:
    slug: str
    lang: str
    title: str
    description: str
    date: date
    tags: list[str]
    html: str

    @property
    def url(self) -> str:
        return f"/ko/posts/{self.slug}/" if self.lang == "ko" else f"/posts/{self.slug}/"


def esc(value: object = "") -> str:
    return html.escape(str(value), quote=True)


def fmt_date(d: date, lang: str) -> str:
    if lang == "ko":
        return f"{d.year}년 {d.month}월 {d.day}일"
    return d.strftime("%B %-d, %Y")


def pick(value: object, lang: str) -> str:
    if isinstance(value, dict):
        return str(value.get(lang) or "")
    return str(value or "")


def render_markdown(body: str) -> str:
    rendered = markdown.markdown(body, extensions=["extra", "sane_lists"])
    return bleach.clean(
        rendered,
        tags=[*bleach.sanitizer.ALLOWED_TAGS, "img", "h1", "h2", "h3", "h4", "h5", "h6",
              "p", "pre", "hr", "table", "thead", "tbody", "tr", "th", "td"],
        attributes={"a": ["href", "title", "rel"], "img": ["src", "alt", "title"], "code": ["class"]},
        protocols=["http", "https", "mailto"],
    )


def read_posts() -> list[Post]:
    posts: list[Post] = []
    for path in sorted(CONTENT.glob("*.md")):
        raw = path.read_text(encoding="utf-8")
        match = re.match(r"^---\n(.*?)\n---\n?(.*)$", raw, re.S)
        if not match:
            raise ValueError(f"{path.name}: front matter is required")
        data = yaml.safe_load(match.group(1)) or {}
        content = match.group(2)
        if data.get("draft"):
            continue

        post_date = data.get("date")
        if isinstance(post_date, datetime):
            post_date = post_date.date()
        if not isinstance(post_date, date):
            raise ValueError(f"{path.name}: a valid date is required")

        # Preferred: one file per post, split by <!-- en --> and <!-- ko -->.
        # Also supported: hello-world.en.md / hello-world.ko.md pairs.
        paired = re.match(r"^(.+)\.(ko|en)\.md$", path.name)
        if paired:
            slug, sections = paired.group(1), {paired.group(2): content}
        else:
            slug = path.stem
            parts = re.split(r"<!--\s*(en|ko)\s*-->", content)
            if len(parts) == 1:
                sections = {data.get("lang") or "en": content}
            else:
                sections = {parts[i]: parts[i + 1].strip() for i in range(1, len(parts), 2)}

        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
            raise ValueError(f"{path.name}: slug must be lowercase letters, numbers, and hyphens")

        for lang, body in sections.items():
            if not body.strip():
                continue
            title = pick(data.get("title"), lang)
            if not title:
                raise ValueError(f"{path.name}: title.{lang} is required")
            posts.append(Post(
                slug=slug, lang=lang, title=title,
                description=pick(data.get("description"), lang),
                date=post_date, tags=data.get("tags") or [],
                html=render_markdown(body),
            ))
    return sorted(posts, key=lambda p: p.date, reverse=True)


def layout(lang: str, title: str, body: str, canonical: str,
           description: str = "", alternate: tuple[str, str] | None = None) -> str:
    c = COPY[lang]
    other_lang = "en" if lang == "ko" else "ko"
    alt = f'<link rel="alternate" hreflang="{alternate[0]}" href="{SITE_URL}{alternate[1]}">' if alternate else ""
    switch_url = alternate[1] if alternate else c["other_home"]
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}{"" if title == SITE_TITLE else f" — {SITE_TITLE}"}</title>
<meta name="description" content="{esc(description or c['tagline'])}">
<link rel="canonical" href="{SITE_URL}{canonical}">
{alt}
<link rel="alternate" type="application/rss+xml" title="{SITE_TITLE}" href="{c['rss']}">
<link rel="stylesheet" href="/style.css">
</head>
<body>
<header class="site-header">
  <a class="site-title" href="{c['home']}">Donghee Na</a>
  <nav>
    <a href="{c['posts']}">{c['archive']}</a>
    <a href="{c['rss']}">RSS</a>
    <a data-lang-switch="{other_lang}" href="{switch_url}">{c['other']}</a>
  </nav>
</header>
<main>{body}</main>
<footer>
  <p>© {datetime.now(timezone.utc).year} Donghee Na · <a href="https://resume.dongheena.com">Resume</a> · <a href="https://github.com/corona10">GitHub</a></p>
</footer>
<script src="/lang.js"></script>
</body>
</html>"""


def post_list(posts: list[Post], lang: str) -> str:
    if not posts:
        return '<p class="muted">No posts yet.</p>'
    items = "".join(f"""
    <li>
      <time datetime="{p.date.isoformat()}">{fmt_date(p.date, lang)}</time>
      <div>
        <a href="{p.url}">{esc(p.title)}</a>
        {f"<p>{esc(p.description)}</p>" if p.description else ""}
      </div>
    </li>""" for p in posts)
    return f'<ol class="post-list">{items}</ol>'


def write(rel: str, text: str) -> None:
    path = DIST / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main() -> None:
    posts = read_posts()
    by_pair = {(p.slug, p.lang): p for p in posts}
    shutil.rmtree(DIST, ignore_errors=True)
    shutil.copytree(ROOT / "public", DIST)

    for lang in ("en", "ko"):
        c = COPY[lang]
        mine = [p for p in posts if p.lang == lang]
        prefix = "ko/" if lang == "ko" else ""
        other = "en" if lang == "ko" else "ko"
        write(f"{prefix}index.html", layout(
            lang, SITE_TITLE,
            f'<h2 class="section-title">{c["latest"]}</h2>{post_list(mine, lang)}',
            c["home"], alternate=(other, c["other_home"]),
        ))
        write(f"{prefix}posts/index.html", layout(
            lang, c["archive"], f"<h1>{c['archive']}</h1>{post_list(mine, lang)}",
            c["posts"], alternate=(other, COPY[other]["posts"]),
        ))
        items = "".join(
            f"<item><title>{esc(p.title)}</title><link>{SITE_URL}{p.url}</link>"
            f"<guid>{SITE_URL}{p.url}</guid>"
            f"<pubDate>{format_datetime(datetime(p.date.year, p.date.month, p.date.day, tzinfo=timezone.utc))}</pubDate>"
            f"<description>{esc(p.description)}</description></item>"
            for p in mine
        )
        write(f"{prefix}rss.xml",
              f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
              f"<title>{SITE_TITLE}</title><link>{SITE_URL}{c['home']}</link>"
              f"<description>{esc(c['tagline'])}</description>{items}</channel></rss>")

    for p in posts:
        other = "en" if p.lang == "ko" else "ko"
        pair = by_pair.get((p.slug, other))
        read_other = f' · <a href="{pair.url}">{COPY[p.lang]["read_other"]}</a>' if pair else ""
        lede = f'<p class="lede">{esc(p.description)}</p>' if p.description else ""
        tags = f'<p class="tags">{" ".join(f"<span>#{esc(t)}</span>" for t in p.tags)}</p>' if p.tags else ""
        body = f"""<article class="prose">
    <p class="post-meta"><time datetime="{p.date.isoformat()}">{fmt_date(p.date, p.lang)}</time>{read_other}</p>
    <h1>{esc(p.title)}</h1>
    {lede}
    {p.html}
    {tags}
  </article>"""
        write(f"{p.url.lstrip('/')}index.html", layout(
            p.lang, p.title, body, p.url, description=p.description,
            alternate=(other, pair.url) if pair else None,
        ))

    urls = ["/", "/ko/", "/posts/", "/ko/posts/", *(p.url for p in posts)]
    write("sitemap.xml",
          '<?xml version="1.0" encoding="UTF-8"?>'
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
          + "".join(f"<url><loc>{SITE_URL}{u}</loc></url>" for u in urls) + "</urlset>")
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n")
    write("404.html", layout("en", "Not found", '<h1>Not found</h1><p><a href="/">Go home</a></p>', "/404.html"))
    print(f"Built {len(posts)} posts into dist/")


if __name__ == "__main__":
    main()
