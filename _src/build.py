"""Build the AURA site: each _src/pages/*.html body goes into _src/layout.html.

    python _src/build.py

A page starts with a comment of its settings:

    <!-- title: Features — AURA | description: ... | nav: features | out: features.html -->

`out` (default: the page's own name) may be in a folder (`docs/user-guide.html`);
the links of the layout then climb back to the site's root. A page may end with
`<!-- SCRIPTS -->` followed by the scripts it needs. The version, the installer
and the announcement are set once, below; pages may use {{version}}, {{size}},
{{installer}}, {{installer_url}}.

GitHub Pages does not publish folders whose name starts with "_": this folder
stays out of the site.
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)

CONFIG = {
    "version": "2.0",
    "size": "250 MB",
    "announce": "panels that move, a new look, DAAP revised, poverty dynamics, survey logit and probit.",
}
CONFIG["installer"] = f"AURA-{CONFIG['version']}-Setup.exe"
CONFIG["installer_url"] = ("https://github.com/aabbdd12/aura/releases/latest/download/"
                           + CONFIG["installer"])
# the subjects of a long page, each on its own page, <folder>/<name>.html, under these tabs
TABS = {
    "features": (("window", "The main window"), ("data", "Data management"), ("estimation", "Estimation"), ("tables", "Tables of results"), ("survey", "Survey data"), ("graphics", "Graphics"), ("scripts", "Scripts"), ("extend", "Extend AURA")),
    "packages": (("daap", "DAAP"), ("subsim", "SUBSIM"), ("desyco", "DESYCO"), ("more", "More packages")),
}
NAVS = ("features", "packages", "learn", "download", "about")


def settings(text):
    m = re.match(r"\s*<!--(.*?)-->\s*", text, re.DOTALL)
    if not m:
        raise SystemExit("a page must start with its settings comment")
    out = {}
    for part in m.group(1).split("|"):
        if ":" in part:
            k, v = part.split(":", 1)
            out[k.strip()] = v.strip()
    return out, text[m.end():]


def stamp(rel):
    """A short fingerprint of a file of the site: {{v:assets/site.css}} in a page gives it, so that
    the address changes with the file and a browser never shows a copy it kept."""
    import hashlib
    with open(os.path.join(SITE, *rel.split("/")), "rb") as f:
        return hashlib.sha1(f.read()).hexdigest()[:10]


def fill(text, values):
    text = re.sub(r"\{\{v:([\w./-]+)\}\}", lambda m: stamp(m.group(1)), text)
    return re.sub(r"\{\{(\w+)\}\}", lambda m: values.get(m.group(1), m.group(0)), text)


def with_tabs(body, rows, k, everything=""):
    """*body* under the tabs of its fellows, rows of (address, name), the k-th one underlined;
    under it, the one before and the one after."""
    tabs = "".join(f'<a href="{{{{root}}}}{at}"{" class=on aria-current=page" if n == k else ""}>{name}</a>'
                   for n, (at, name) in enumerate(rows))
    before, after = (rows[k - 1] if k else None), (rows[k + 1] if k + 1 < len(rows) else None)
    around = (f'<a href="{{{{root}}}}{before[0]}">&larr; {before[1]}</a>' if before else "<span></span>",
              everything or "<span></span>",
              f'<a href="{{{{root}}}}{after[0]}">{after[1]} &rarr;</a>' if after else "<span></span>")
    return (f'<nav class="tabs" aria-label="Pages"><div class="wrap">{tabs}</div></nav>\n{body.strip()}\n'
            # on a phone, the tab of this page is brought into view
            '<script>(function (t) { var a = t.querySelector(".on"); t.scrollLeft = a.offsetLeft - (t.clientWidth - a.offsetWidth) / 2; })'
            '(document.querySelector(".tabs .wrap"));</script>\n'
            f'<nav class="around" aria-label="Before and after"><div class="wrap">{"".join(around)}</div></nav>')


def releases(meta, body):
    """release-notes.html holds the article of every version, the latest first: the site shows
    a page for each, the latest at release-notes.html, the others at releases/<version>.html.
    An old link release-notes.html#v1.7 still opens the notes of 1.7."""
    found = [(m.group(1), m.group(0)) for m in re.finditer(r'<article class="release" id="v([\d.]+)">.*?</article>', body, re.S)]
    rows = [("release-notes.html" if n == 0 else f"releases/{v}.html", v) for n, (v, _a) in enumerate(found)]
    top = body[:body.index('<section class="block">')]
    for n, (v, article) in enumerate(found):
        article = article.replace('src="images/', 'src="{{root}}images/')
        page = f'<section class="block">\n  <div class="wrap" style="max-width:960px">\n{article}\n  </div>\n</section>'
        page = with_tabs((top if n == 0 else "") + page, rows, n)
        if n == 0:                                    # the page's head, then the tabs
            tabs, rest = page.split("</nav>\n", 1)
            page = rest.replace("</section>\n", "</section>\n" + tabs + "</nav>\n", 1)
            page += ("\n<!-- SCRIPTS --><script>\n  var asked = /^#v([\\d.]+)$/.exec(location.hash);\n"
                     f'  if (asked && asked[1] !== "{v}") location.replace("releases/" + asked[1] + ".html");\n</script>')
        yield dict(meta, out=rows[n][0], title=f"AURA {v} — release notes"), page


def build():
    layout = open(os.path.join(HERE, "layout.html"), encoding="utf-8").read()
    top = os.path.join(HERE, "pages")                # its sub-folders too (the guides' chapters)
    pages = sorted(os.path.relpath(os.path.join(d, f), top) for d, _s, fs in os.walk(top)
                   for f in fs if f.endswith(".html"))
    todo = []
    for name in pages:
        meta, body = settings(open(os.path.join(top, name), encoding="utf-8").read())
        meta.setdefault("out", name)
        todo += releases(meta, body) if name == "release-notes.html" else [(meta, body)]
    for meta, body in todo:
        out = meta["out"]
        depth = out.count("/")
        scripts = ""
        if "<!-- SCRIPTS -->" in body:
            body, scripts = body.split("<!-- SCRIPTS -->", 1)
        if meta.get("tabs"):
            group = meta["tabs"]
            body = with_tabs(body, [(f"{group}/{n}.html", t) for n, t in TABS[group]],
                             [n for n, _t in TABS[group]].index(meta["tab"]),
                             f'<a href="{{{{root}}}}{group}.html">All {group}</a>')
        values = dict(CONFIG)
        values.update({
            "title": meta.get("title", "AURA"),
            "description": meta.get("description", ""),
            "root": "../" * depth,
            "head": meta.get("head", ""),
        })
        page = layout
        for nav in NAVS:
            page = page.replace("{{on:%s}}" % nav, " on" if meta.get("nav") == nav else "")
        page = page.replace("{{body}}", fill(body.strip(), values))
        page = page.replace("{{scripts}}", scripts.strip())
        page = fill(page, values)
        path = os.path.join(SITE, *out.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(page)
        print("wrote", out)


if __name__ == "__main__":
    build()
