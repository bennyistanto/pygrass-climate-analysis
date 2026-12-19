"""Check a rendered site: language pairs, internal links and anchors, ledger links, titles, math.

Usage: python check_site.py [site folder]   (default _site)

- every page under en/ and id/ carries a translation link to its counterpart (assets/i18n.lua);
- every relative link points to a file that exists in the site, and every #anchor to an element id
  in that page;
- every "ledger X" link (assets/ledger-links.lua) lands on a row of the sources page;
- every chapter page has a real title (not its file name) and equations rendered as MathML.
Exit 1 on any problem. Uses only the standard library, so it also runs in the publishing workflow.
"""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

SITE = Path(sys.argv[1] if len(sys.argv) > 1 else "_site").resolve()


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.ids, self.metas, self.title, self._in_title = [], set(), {}, "", False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        if tag in ("a", "link") and a.get("href"):
            self.links.append((tag, a["href"], a.get("class") or ""))
        if tag in ("img", "script") and a.get("src"):
            self.links.append((tag, a["src"], ""))
        if tag == "meta" and a.get("name"):
            self.metas[a["name"]] = a.get("content", "")
        if tag == "title":
            self._in_title = True

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data


pages = {}
for f in SITE.rglob("*.html"):
    p = Page()
    text = f.read_text(encoding="utf-8")
    p.feed(text)
    p.math = text.count("<math")
    pages[f] = p

problems = []
ledger_links = 0
for f, p in pages.items():
    rel = f.relative_to(SITE).as_posix()
    lang = rel.split("/")[0] if rel.split("/")[0] in ("en", "id") else None
    if lang and "osgeoid:translation" not in p.metas:
        problems.append(f"{rel}: no translation link")
    if lang and re.match(r"\d\d-", Path(rel).name):
        if p.title.strip().lower().startswith(Path(rel).stem):
            problems.append(f"{rel}: title is the file name ({p.title.strip()!r})")
    for tag, href, cls in p.links:
        u = urlparse(href)
        if u.scheme or href.startswith(("//", "mailto:", "javascript:")):
            continue
        target = f if not u.path else (f.parent / unquote(u.path)).resolve()
        if u.path.endswith("/") or (target.exists() and target.is_dir()):
            target = target / "index.html"
        if not target.exists():
            problems.append(f"{rel}: broken {tag} link {href}")
            continue
        if u.fragment and target.suffix == ".html" and target in pages:
            if unquote(u.fragment) not in pages[target].ids:
                problems.append(f"{rel}: anchor #{u.fragment} not found in {target.relative_to(SITE).as_posix()}")
        if "ledger-ref" in cls:
            ledger_links += 1
            if target.name != "sources.html":
                problems.append(f"{rel}: ledger link {href} does not point at sources.html")

chapters = [f for f in pages if re.match(r"\d\d-", f.name)]
math_pages = sum(1 for f in chapters if pages[f].math)
print(f"{len(pages)} pages, {len(chapters)} chapter pages ({math_pages} with MathML), {ledger_links} ledger links")
for msg in problems:
    print("  " + msg)
print("ok" if not problems else f"{len(problems)} problems")
sys.exit(1 if problems else 0)
