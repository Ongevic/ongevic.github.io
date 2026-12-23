"""Add search and link-preview tags to the built site, plus sitemap.xml and robots.txt.

Usage: python add_seo.py <book dir> <site url>

Each Markdown page sets its own description with a comment on its first line:
    <!-- description: One sentence about the page. -->
Pages without one keep the site-wide description from book.toml.
"""
import html
import re
import sys
from pathlib import Path

book, site = Path(sys.argv[1]), sys.argv[2].rstrip("/")
SKIP = {"404.html", "print.html", "toc.html"}
META = re.compile(r'<meta name="description" content="([^"]*)">')
COMMENT = re.compile(r"<!--\s*description:\s*(.+?)\s*-->", re.S)

urls = []
for page in sorted(book.glob("*.html")):
    if page.name in SKIP or page.name.startswith("google"):  # verification file stays as sent
        continue
    text = page.read_text(encoding="utf-8")
    default = META.search(text)
    title = re.search(r"<title>(.*?)</title>", text, re.S)
    if not default or not title:
        sys.exit(f"{page.name}: no description or title tag; did the mdBook template change?")

    own = COMMENT.search(text)
    description = html.escape(own.group(1)) if own else default.group(1)
    url = f"{site}/" if page.name == "index.html" else f"{site}/{page.name}"
    share_title = title.group(1).removeprefix("Home - ")
    tags = "\n        ".join([
        f'<meta name="description" content="{description}">',
        f'<link rel="canonical" href="{url}">',
        '<meta property="og:type" content="website">',
        f'<meta property="og:title" content="{share_title}">',
        f'<meta property="og:description" content="{description}">',
        f'<meta property="og:url" content="{url}">',
        f'<meta property="og:image" content="{site}/assets/social-card.png">',
        '<meta name="twitter:card" content="summary_large_image">',
    ])
    text = META.sub(lambda _: tags, text, count=1)
    page.write_text(text, encoding="utf-8", newline="\n")
    urls.append(url)

if not urls:
    sys.exit("No pages found")

entries = "".join(f"  <url><loc>{html.escape(u)}</loc></url>\n" for u in urls)
(book / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    f"{entries}</urlset>\n", encoding="utf-8", newline="\n")
(book / "robots.txt").write_text(
    f"User-agent: *\nAllow: /\n\nSitemap: {site}/sitemap.xml\n", encoding="utf-8", newline="\n")
print(f"Tagged {len(urls)} pages for {site}")
