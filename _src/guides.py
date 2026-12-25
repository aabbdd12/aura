"""Write the guides' pages from AURA's Markdown guides, one page per chapter, as in
the AURA Guide window: docs/user-guide.html and docs/developer-guide.html list the
chapters; docs/user-guide/<chapter>.html holds one chapter, with the list of all the
chapters beside it (the chapter read open on its sections); all.html holds the whole
guide in one page.

    python _src/guides.py [path-to-AURA]        (default: C:\\dev_aura)

Sources: <AURA>/docs/user_guide/*.md and docs/developer_guide/*.md, written by
tools/build_user_guide.py and tools/build_dev_guide.py; the images of docs/images.
The pages go to _src/pages/docs/..., which build.py turns into the site's pages.
The AURADB reference, docs/AURADB_Reference.md, is one file: a page for each of its parts.
"""
import html
import os
import re
import shutil
import sys

import markdown

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
AURA = sys.argv[1] if len(sys.argv) > 1 else r"C:\dev_aura"
OUT = os.path.join(HERE, "pages", "docs")
GUIDES = (
    ("user_guide", "user-guide", "User Guide",
     "The AURA User Guide: the interface, the command language, data, statistics and "
     "estimation, survey data, graphics, scripts and packages."),
    ("developer_guide", "developer-guide", "Developer Guide",
     "The AURA Developer Guide: write your own commands as Python modules, with their "
     "results, tables, graphs, help pages, demos, dialog boxes and packages."),
)
REFERENCE = ("AURADB_Reference.md", "auradb-reference", "AURADB Reference",
             "The AURADB reference: the language of AURA's dialog boxes and the Dialog Studio "
             "that writes and tries them.")
OTHER = {"user_guide": "user-guide", "developer_guide": "developer-guide"}
LINK = re.compile(r"\[([^\]]+)\]\(([\w.-]+)\.md\)")


def convert(text):
    md = markdown.Markdown(extensions=["tables", "fenced_code", "toc", "sane_lists"],
                           extension_configs={"toc": {"toc_depth": "2-3"}})
    return md.convert(text), md.toc_tokens


def links(body, here):
    """Links among the guides' pages: X.md → X.html, the other guide's folder renamed;
    a link to AURA's source files (not on the site) keeps its name, as code."""
    for folder, slug in OTHER.items():
        body = body.replace(f'href="../{folder}/', f'href="../{slug}/')
    body = re.sub(r'href="([^"#:]+?)\.md(#[^"]*)?"', lambda m: f'href="{m.group(1)}.html{m.group(2) or ""}"', body)
    if here == "front":                       # the front page sits one folder up
        body = re.sub(r'href="(?!\.\./|https?:|#)([^"]+\.html[^"]*)"', r'href="{slug}/\1"', body)
    body = re.sub(r'<a href="\.\./\.\./[^"]+">(.*?)</a>', r"<code>\1</code>", body)
    return body


def page(title, desc, out, nav, body):
    text = (f"<!-- title: {title} — AURA | description: {desc} | nav: learn | out: {out} -->\n\n"
            f'<div class="wrap docs">\n<nav class="toc" aria-label="Contents">\n{nav}\n</nav>\n'
            f'<article class="doc">\n{body}\n</article>\n</div>\n')
    # the guides' text braces must not be read as the site's {{placeholders}}
    return text.replace("{{", "&#123;&#123;").replace("}}", "&#125;&#125;")


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def copy_images():
    src = os.path.join(AURA, "docs", "images")
    dst = os.path.join(SITE, "docs", "images")
    n = 0
    for here, _dirs, files in os.walk(src):
        for f in files:
            if f.lower().endswith((".png", ".jpg", ".gif", ".svg")):
                rel = os.path.relpath(os.path.join(here, f), src)
                os.makedirs(os.path.dirname(os.path.join(dst, rel)), exist_ok=True)
                shutil.copy2(os.path.join(here, f), os.path.join(dst, rel))
                n += 1
    return n


def guide(folder):
    """The text of a guide: its index, {chapter: its text}, the whole."""
    src = os.path.join(AURA, "docs", folder)
    read = lambda name: open(os.path.join(src, name + ".md"), encoding="utf-8").read()    # noqa: E731
    index = read("index")
    return index, {name: read(name) for _label, name in LINK.findall(index)}, read("all")


def reference(name):
    """The same, of the AURADB reference: a chapter is a "## 1. A First Dialog" and what follows
    it.  Its links that open an example in the Dialog Studio say where the example is."""
    text = open(os.path.join(AURA, "docs", name), encoding="utf-8").read()
    text = re.sub(r"\[▶ Open (Example [\d.]+) in the Dialog Studio\]\(auradb:([\w.]+)\)",
                  r"*In AURA: Dialog Studio, File → Open Example, \2*", text)
    text = re.sub(r"\[([^\]]+)\]\(auradb:[\w.]+\)", r"\1", text)
    text = text.replace("Under each example, a link opens it in the Dialog Studio.",
                        "In AURA, a link under each example opens it in the Dialog Studio.")
    text = text.replace("The link under each example (", "In AURA, the link under each example (")
    text = text.replace("](images/", "](../images/")
    parts, front, fenced = {}, [], False
    now = front
    for line in text.splitlines():
        fenced ^= line.lstrip().startswith("```")
        m = None if fenced else re.match(r"## (\d+)\. (.+)", line)
        if m:
            now = parts.setdefault(f"{int(m.group(1)):02d}_" + re.sub(r"\W+", "_", m.group(2).lower()).strip("_"), [])
        now.append(line)
    parts = {k: "\n".join(v).rstrip("-\n ") + "\n" for k, v in parts.items()}
    index = "\n".join(front).rstrip("-\n ") + "\n\n" + "".join(
        f"- [{v.splitlines()[0][3:]}]({k}.md)\n" for k, v in parts.items())
    return index, parts, text


def main():
    print("images:", copy_images())
    for folder, slug, title, desc in GUIDES + (REFERENCE,):
        index, texts, whole = reference(folder) if folder.endswith(".md") else guide(folder)
        chapters = [(name, label) for label, name in LINK.findall(index)]
        heads = {}                               # chapter → (its title, its sections)
        bodies = {}
        for name, label in chapters:
            body, tokens = convert(texts[name])
            bodies[name] = links(body, "chapter")
            top = tokens[0] if tokens else {"name": label, "children": []}
            heads[name] = (html.unescape(top["name"]), [(c["id"], html.unescape(c["name"]))
                                                         for c in top.get("children", [])])

        def nav(current, prefix):
            out = [f'<a class="l2" href="{prefix}../{slug}.html">Guide Contents</a>']
            for name, _label in chapters:
                head, sections = heads[name]
                cls = "l2 on" if name == current else "l2"
                out.append(f'<a class="{cls}" href="{prefix}{name}.html">{html.escape(head)}</a>')
                if name == current:
                    out.extend(f'<a class="l3" href="#{i}">{html.escape(s)}</a>' for i, s in sections)
            out.append(f'<a class="l2" href="{prefix}all.html">The whole guide in one page</a>')
            return "\n".join(out)

        # the front page: the guide's title and its chapters
        body, _t = convert(index)
        front = page(title, desc, f"docs/{slug}.html",
                     nav(None, f"{slug}/").replace(f'href="{slug}/../', 'href="'),
                     links(body, "front").replace("{slug}", slug))
        write(os.path.join(OUT, f"{slug}.html"), front)
        for name, _label in chapters:
            head = heads[name][0]
            write(os.path.join(OUT, slug, name + ".html"),
                  page(f"{head} — {title}", desc, f"docs/{slug}/{name}.html", nav(name, ""), bodies[name]))
        body, _t = convert(whole)
        write(os.path.join(OUT, slug, "all.html"),
              page(title, desc, f"docs/{slug}/all.html", nav("all", ""), links(body, "chapter")))
        print(f"{slug}: front page, {len(chapters)} chapters, the whole guide")


if __name__ == "__main__":
    main()
