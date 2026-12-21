# MBFC + SH article publishing

The article library is a static, dependency-free system. It works on the existing GitHub Pages site, including when JavaScript is disabled. JavaScript enhances the library with keyword search, weighted relevance, theme/topic filters and sorting; article HTML and links are always present.

## Publish an article

1. Put the final **original** manuscript in `article-content/<slug>.html`, as an HTML fragment with headings, paragraphs, lists, figures and captions. Do not include the Medium website navigation, subscription forms or recommendation widgets.
2. Save the original cover and any in-article illustrations in a directory such as `article-images/`. Reference them from the website root, with descriptive alt text. Do not commit unpublished content to this public repository.
3. Add an entry in `article-content/catalog.json`. Include title, subtitle, summary, slug, confirmed publication date (YYYY-MM-DD), book numbers (1–4, multiple allowed), a consistent set of keyword tags, `kind: "full"`, cover path and alt text, and the optional published Medium URL. For an existing published overview, replace its fragment with the original text, set the kind to full, and add the original cover. Keep slug stable so existing links do not break.
4. Run `python3 tools/build_articles.py` from the repository root. It generates the article pages, searchable index, homepage's latest articles, each book's related articles, resources' article links, related articles on article pages and sitemap.
5. Review the generated pages, commit the source and generated output together, then publish.

Book categories: 1 Framework (The Improvement Compass), 2 Judgment (The Decision Lens), 3 Organizations (Decision Architecture), 4 Capability (Leadership Leverage).

Maintain the site as the preferred original publication. After the site's article is published, set the canonical URL in the corresponding Medium article to its permanent website URL:
`https://mbfcsh.com/article-<slug>.html`.
Do not use a Medium edit URL as a public link. Existing overview pages remain explicitly labeled until replaced with complete manuscripts. No publication date has been invented for an unverified article.

The publishing script never edits the site's domain configuration, original books, imagery, PDF resources or existing navigation structure.
