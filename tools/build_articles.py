#!/usr/bin/env python3
"""Build static MBFC + SH article pages and their cross-links (Python 3, stdlib only)."""
from pathlib import Path
from datetime import date
from html import escape
from html.parser import HTMLParser
import json
import re

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "article-content"
SITE = "https://mbfcsh.com/"
BOOKS = {
    1: ("Framework", "The Improvement Compass"),
    2: ("Judgment", "The Decision Lens"),
    3: ("Organizations", "Decision Architecture"),
    4: ("Capability", "Leadership Leverage"),
}
MEDIUM = "https://mbfcsh.medium.com/"
START = "<!-- BEGIN GENERATED ARTICLE LINKS -->"
END = "<!-- END GENERATED ARTICLE LINKS -->"

def e(value):
    return escape(str(value), quote=True)

class ArticleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
    def handle_data(self, data):
        self.parts.append(data.strip())
    def handle_starttag(self, tag, attrs):
        if tag == "img":
            self.parts.append(dict(attrs).get("alt", ""))
    def result(self):
        return " ".join(part for part in self.parts if part)

def path(a):
    return "article-" + a["slug"] + ".html"

def date_label(value):
    d = date.fromisoformat(value)
    return f"{d.strftime('%B')} {d.day}, {d.year}"

def date_markup(a):
    return f'<time datetime="{e(a["date"])}">{e(date_label(a["date"]))}</time>' if a.get("date") else ""

def cover(a, detail=False):
    if not a.get("cover"):
        return ""
    alt = e(a.get("coverAlt") or a["title"])
    return f'<figure class="article-cover{" article-cover-detail" if detail else ""}"><img src="{e(a["cover"])}" alt="{alt}"{" loading=\"lazy\"" if not detail else ""}></figure>'

def external(a, title="Read on Medium ↗"):
    return f'<a href="{e(a["medium"])}" target="_blank" rel="noopener noreferrer">{title}</a>' if a.get("medium") else ""

def card(a, search=False):
    categories = " · ".join(BOOKS[b][0] for b in a["books"])
    status = "Article overview" if a["kind"] == "overview" else "Read article"
    meta = date_markup(a)
    extra = f' data-slug="{e(a["slug"])}"' if search else ""
    tags = ""
    if search:
        tags = '<ul class="article-tags" aria-label="Topics">' + "".join(f'<li>{e(t)}</li>' for t in a["tags"]) + '</ul>'
    return (f'<article class="article-card"{extra}>{cover(a)}<div class="article-topic">{e(categories)}</div>'
            f'<h3><a href="{path(a)}">{e(a["title"])}</a></h3>'
            f'<p>{e(a["summary"])}</p><div class="article-card-meta">{meta}</div>{tags}'
            f'<div class="article-links"><a href="{path(a)}">{status} →</a>{external(a)}</div></article>')

def section(title, intro, articles, link="articles.html", section_id=""):
    return (f'<section class="articles-home soft"{section_id}><div class="wrap"><div class="section-title">'
            f'<h2>{e(title)}</h2><p>{e(intro)}</p></div><div class="article-grid">'
            + "".join(card(a) for a in articles) +
            f'</div><div class="actions"><a class="btn primary" href="{link}">Browse and Search Articles</a></div></div></section>')

def related(a, items):
    tags = set(a["tags"])
    books = set(a["books"])
    options = [b for b in items if b is not a and (books.intersection(b["books"]) or tags.intersection(b["tags"]))]
    return sorted(options, key=lambda b: (len(tags.intersection(b["tags"]))*2 + len(books.intersection(b["books"])), b.get("date") or ""), reverse=True)[:3]

def replace_generated(filename, content, initial_pattern=None, before=None):
    file = ROOT / filename
    old = file.read_text()
    block = START + content + END
    if START in old:
        result, count = re.subn(re.escape(START)+r".*?"+re.escape(END), lambda _: block, old, flags=re.S)
    elif initial_pattern:
        result, count = re.subn(initial_pattern, lambda _: block, old, count=1, flags=re.S)
    elif before:
        count = old.count(before)
        result = old.replace(before, block + before, 1)
    else:
        raise ValueError(filename)
    if count != 1:
        raise ValueError(f"Cannot locate the unique article insertion point in {filename}")
    if result != old:
        file.write_text(result)

def main():
    items = json.loads((SOURCE/"catalog.json").read_text())
    seen = set()
    for a in items:
        slug = a["slug"]
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) or slug in seen:
            raise ValueError(f"Invalid or duplicate slug: {slug}")
        seen.add(slug)
        if a["kind"] not in {"overview","full"} or not a["books"] or any(b not in BOOKS for b in a["books"]):
            raise ValueError(f"Invalid article kind or books: {slug}")
        if a.get("date"):
            date.fromisoformat(a["date"])
        if a.get("medium") and not a["medium"].startswith(("https://mbfcsh.medium.com/","https://medium.com/")):
            raise ValueError(f"Invalid Medium URL: {slug}")
        if a["kind"] == "full" and (not a.get("date") or not a.get("cover")):
            raise ValueError(f"Full article requires confirmed date and original cover: {slug}")
        if a.get("cover") and not a["cover"].startswith("https://") and not (ROOT/a["cover"]).is_file():
            raise ValueError(f"Missing cover: {slug}")
        a["body"] = (SOURCE/f"{slug}.html").read_text().strip()
        parser = ArticleText()
        parser.feed(a["body"])
        a["bodyText"] = parser.result()
        if not a["bodyText"]:
            raise ValueError(f"Empty article: {slug}")
    items.sort(key=lambda a:(a.get("date") or "",a["title"]), reverse=True)
    published = [a for a in items if a.get("date")]
    old_index = (ROOT/"articles.html").read_text()
    nav = re.search(r'<nav class="top">.*?</nav>', old_index,re.S).group()
    footer = re.search(r"<footer>.*?</footer>",old_index,re.S).group()
    def doc(title,description,filename,content,extras=""):
        return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                f'<title>{e(title)} | MBFC + SH</title><meta name="description" content="{e(description)}">'
                f'<link rel="canonical" href="{SITE}{filename}"><link rel="stylesheet" href="site.css"><link rel="icon" href="favicon.png" type="image/png">{extras}'
                f'</head><body>{nav}{content}{footer}</body></html>\n')

    for a in items:
        byline = "Daniel Nichols" + (" · "+date_markup(a) if a.get("date") else "") + (" · Article overview" if a["kind"]=="overview" else "")
        books = "".join(f'<a class="btn secondary" href="book-{b}.html">{e(BOOKS[b][1])}</a>' for b in a["books"])
        medium_cta = ""
        if a.get("medium"):
            text = "Read the full article on Medium ↗" if a["kind"]=="overview" else "Also available on Medium ↗"
            medium_cta = f'<a class="btn secondary" href="{e(a["medium"])}" target="_blank" rel="noopener noreferrer">{text}</a>'
        category = " · ".join(BOOKS[b][0] for b in a["books"])
        header = (f'<header class="article-detail-hero"><div class="wrap article-reading"><a class="article-back" href="articles.html">← All articles</a>'
                  f'<div class="article-topic">{e(category)}</div><h1>{e(a["title"])}</h1><p class="lead">{e(a["subtitle"])}</p>'
                  f'<p class="article-byline">{byline}</p>{cover(a,True)}</div></header>')
        body = (f'<section class="article-detail"><div class="wrap article-reading"><div class="article-prose">{a["body"]}</div>'
                f'<div class="article-detail-actions">{medium_cta}{books}</div><p><a class="article-back" href="articles.html">← Browse all articles</a></p></div></section>')
        recs = related(a,items)
        related_section = section("Related Articles","Continue exploring these ideas.",recs) if recs else ""
        extra = (f'<meta property="og:type" content="article"><meta property="og:title" content="{e(a["title"])}">'
                 f'<meta property="og:description" content="{e(a["subtitle"])}"><meta property="og:url" content="{SITE}{path(a)}">')
        if a.get("cover"):
            url = a["cover"] if a["cover"].startswith("https://") else SITE+a["cover"]
            extra += f'<meta property="og:image" content="{e(url)}">'
        if a["kind"]=="full":
            schema={"@context":"https://schema.org","@type":"Article","headline":a["title"],"description":a["subtitle"],"datePublished":a["date"],"author":{"@type":"Person","name":"Daniel Nichols"},"mainEntityOfPage":SITE+path(a),"image":url}
            extra+='<script type="application/ld+json">'+json.dumps(schema,ensure_ascii=False).replace("<","\\u003c")+'</script>'
        (ROOT/path(a)).write_text(doc(a["title"],a["subtitle"],path(a),"<main>"+header+body+related_section+"</main>",extra))

    tags = sorted(set(t for a in items for t in a["tags"]))
    options = "".join(f'<option value="{b}">{e(n)} — {e(book)}</option>' for b,(n,book) in BOOKS.items())
    topics = "".join(f'<option value="{e(t)}">{e(t)}</option>' for t in tags)
    controls = f"""<div class="article-controls" hidden>
<div class="article-search-field"><label for="article-search">Search articles</label><input type="search" id="article-search" placeholder="Search by keyword, title or topic" autocomplete="off"></div>
<div><label for="article-book-filter">Book / theme</label><select id="article-book-filter"><option value="">All themes</option>{options}</select></div>
<div><label for="article-topic-filter">Topic</label><select id="article-topic-filter"><option value="">All topics</option>{topics}</select></div>
<div><label for="article-sort">Sort by</label><select id="article-sort"><option value="new">Newest first</option><option value="relevance">Relevance</option><option value="old">Oldest first</option><option value="az">Title A–Z</option></select></div>
<button type="button" class="btn secondary" id="article-clear">Clear filters</button></div>"""
    data = [{**{k:a[k] for k in ("slug","title","subtitle","summary","date","books","tags","bodyText","kind")}, "bookText":" ".join(" ".join(BOOKS[b]) for b in a["books"])} for a in items]
    index_json = json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    hero = f'<header class="hero articles-hero"><div class="wrap"><h1>Articles &amp; Insights</h1><h2>Ideas for better decisions and better organizations.</h2><p class="lead">Explore practical perspectives on continuous improvement, judgment, organizational design and leadership from Daniel Nichols, author of the MBFC + SH series.</p><div class="actions"><a class="btn secondary" href="{MEDIUM}" target="_blank" rel="noopener noreferrer">Follow Daniel on Medium ↗</a></div></div></header>'
    listing = '<main><section class="articles-section"><div class="wrap">'+controls+'<p id="article-count" class="article-count" aria-live="polite"></p><div id="article-grid" class="article-grid">'+''.join(card(a,True) for a in items)+'</div><p id="article-empty" hidden>No articles match these filters. Try a different keyword or clear the filters.</p><div class="actions"><a class="btn secondary" href="'+MEDIUM+'" target="_blank" rel="noopener noreferrer">View articles on Medium ↗</a></div></div></section></main>'
    (ROOT/"articles.html").write_text(doc("Articles & Insights","Search articles on MBFC + SH, continuous improvement, decision-making, organizational design and leadership.","articles.html",hero+listing+'<script id="article-index" type="application/json">'+index_json+'</script><script src="article-search.js" defer></script>'))
    replace_generated("index.html",section("Latest Articles","Practical perspectives on improvement, decisions, organizations and leadership.",published[:3],section_id=' id="articles"'),initial_pattern=r'<section class="articles-home soft" id="articles">.*?</section>')
    for b, (_, book) in BOOKS.items():
        choices=[a for a in items if b in a["books"]][:3]
        replace_generated(f"book-{b}.html",section("Related Articles & Insights",f"Explore ideas connected with {book}.",choices,link=f"articles.html?book={b}"),before='<section class="final">')
    replace_generated("resources.html",section("Articles & Insights","Explore the latest perspectives and search by topic or book.",published[:3]),before='<section class="final">')
    sitemap=ROOT/"sitemap.xml"
    xml=sitemap.read_text()
    xml=re.sub(r"(?m)^[ \t]*<url><loc>https://mbfcsh\.com/article-[^<]+</loc>[^\n]*?</url>[ \t]*\r?\n", "", xml)
    xml=xml.replace("</urlset>","".join(f'  <url><loc>{SITE}{path(a)}</loc><changefreq>monthly</changefreq><priority>.7</priority></url>\n' for a in items)+"</urlset>")
    sitemap.write_text(xml)
    print(f"Built {len(items)} articles, {len(published)} confirmed publication dates, {sum(a['kind']=='full' for a in items)} full manuscripts.")

if __name__=="__main__":
    main()
