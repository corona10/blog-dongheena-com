# blog.dongheena.com

Donghee Na's personal blog. Plain Markdown in Git, built into a static site and deployed on Cloudflare Pages.

## Writing a post

One Markdown file per post, under `content/posts/`:

```markdown
---
title:
  en: "Post title"
  ko: "글 제목"
date: 2026-12-27
description:
  en: "One or two sentences shown in the list and in search results."
  ko: "목록과 검색 결과에 보일 한두 문장."
tags: [python, infrastructure]
---

<!-- en -->

English body.

<!-- ko -->

한국어 본문.
```

Write only one language section if that is all you have. The post then appears only in that language's home, archive, and RSS. Add the other section later and the two versions are linked automatically.

For a single-language post you can also skip the markers and set `lang: ko` (or `en`) in the front matter.

URLs:

- English: `/posts/hello-world/`
- Korean: `/ko/posts/hello-world/`

Add `draft: true` to the front matter to keep a post unpublished.

## Local development

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python build.py
.venv/bin/python -m http.server 4321 --directory dist
```

Open http://localhost:4321.

## Deploying on Cloudflare Pages

Connect this Git repository to Cloudflare Pages with:

- Production branch: `main`
- Build command: `pip install -r requirements.txt && python build.py`
- Build output directory: `dist`

Then add `blog.dongheena.com` as a custom domain for the Pages project. After that, pushing Markdown to `main` publishes the post.
