"""Write _src/pages/commands.html — the command reference — from AURA's help pages.

    python _src/commands.py [path-to-AURA]        (default: C:\\dev_aura)

Each auru/<name>.aurh starts with "# name — what it does": the line gives the
command and its description. The category of each command is kept in
_src/command_categories.json; a help page not listed there stops the script,
so that a new command is given its place on purpose.
"""
import glob
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AURA = sys.argv[1] if len(sys.argv) > 1 else r"C:\dev_aura"
TOPICS = "Help topics"            # pages of help that are not commands
ORDER = ["Data & variables", "Explore & summarize", "Estimation & tests", "Survey", "Graphics",
         "Programming & results", "System & help", "Distributive analysis (DAAP)",
         "Price reforms (SUBSIM)", "Demand systems (DESYCO)", TOPICS]
SHORT = dict(zip(ORDER, ("data", "explore", "estimation", "survey", "graphics", "programming", "system",
                         "daap", "subsim", "desyco", "topics")))
TAB = dict(zip(ORDER, ("Data", "Explore", "Estimation", "Survey", "Graphics", "Programming", "System",
                       "DAAP", "SUBSIM", "DESYCO", "Topics")))
# other spellings of a command, and the words of a page of topics: found by a search, not shown
SPELLINGS = {"comment", "bys", "noi", "qui", "dist", "jtables", "jgraphs", "taggr", "gaggr",
             "graphsave", "graphuse", "graphclear", "graphmem", "graphlist", "graphdir"}


def others():
    """{page: the other commands it describes}: vif, imtest and ovtest are in hettest."""
    sys.path.insert(0, AURA)
    from core.command_names import HELP_ALIASES
    out = {}
    for name, page in HELP_ALIASES.items():
        out.setdefault(page, []).append(name)
    return out


def pages():
    out = {}
    for path in glob.glob(os.path.join(AURA, "auru", "*.aurh")):
        name = os.path.splitext(os.path.basename(path))[0]
        first = open(path, encoding="utf-8").read().lstrip().split("\n", 1)[0]
        m = re.match(r"#\s*\S+\s+[—–-]+\s+(.*)", first)
        desc = (m.group(1) if m else first.lstrip("# ")).strip()
        desc = re.sub(r"\s*\((?:SUBSIM|DESYCO)\)$", "", desc)      # its tab says it
        out[name] = desc[:1].upper() + desc[1:]
    return out


def main():
    cats = json.load(open(os.path.join(HERE, "command_categories.json"), encoding="utf-8"))
    found = pages()
    unplaced = sorted(set(found) - set(cats))
    if unplaced:
        raise SystemExit("give these commands a category in command_categories.json: "
                         + ", ".join(unplaced))
    rows = sorted(found.items(), key=lambda kv: (ORDER.index(cats[kv[0]]), kv[0]))
    also = others()
    size = {c: [n for n in found if cats[n] == c] for c in ORDER}
    shown = {n: [x for x in also.get(n, []) if x not in SPELLINGS] for n in found}
    total = sum(1 + len(shown[n]) for n in found if cats[n] != TOPICS)
    buttons = [f'<a id="{SHORT[c]}" href="#{SHORT[c]}" data-f="{SHORT[c]}" data-kind="{html.escape(c)}">{TAB[c]}</a>' for c in ORDER]
    buttons.append('<a id="all" href="#all" data-f="all" data-kind="all the kinds">All</a>')
    trs = []
    for name, desc in rows:
        c = cats[name]
        words = " ".join([name, *also.get(name, []), desc.lower()])
        extra = (' <span class="also">Also here: ' + ", ".join(f"<b>{html.escape(x)}</b>" for x in shown[name]) + "</span>"
                 if shown[name] else "")
        trs.append(f'<tr data-cat="{SHORT[c]}" data-name="{html.escape(name)}" data-words="{html.escape(words)}">'
                   f'<td class="cmd">{html.escape(name)}</td>'
                   f'<td>{html.escape(desc)}{extra}</td><td class="cat"><span class="pill">{html.escape(c)}</span></td></tr>')
    page = f"""<!-- title: Command reference — AURA | description: Every AURA command and what it does, from the in-app help: data, estimation, survey, graphics, programming, DAAP, SUBSIM and DESYCO. | nav: learn | out: commands.html -->

<section class="page-head">
  <div class="wrap">
    <p class="eyebrow">Reference</p>
    <h1>Command reference</h1>
    <p>The {total} commands of AURA {{{{version}}}} and of its packages, and what each one does. In AURA, type <span class="k">help regress</span> for the syntax of a command, its options, and examples that you run with a click.</p>
  </div>
</section>

<div class="wrap">
  <div class="controls">
    <input id="q" class="search" type="search" placeholder="Search all the commands: a name, or what you want to do (poverty, merge, table…)" aria-label="Search the commands">
    <nav class="tabs in" id="filters" aria-label="Kinds of commands"><div class="wrap">{''.join(buttons)}</div></nav>
  </div>
  <p class="count" id="count" aria-live="polite"></p>
  <table class="cmds" id="cmds">
    <thead><tr><th>Command</th><th>What it does</th><th class="cat">Kind</th></tr></thead>
    <tbody id="tb">
{chr(10).join(trs)}
    </tbody>
  </table>
  <p id="empty" style="display:none;color:var(--muted)">No command matches.</p>
  <div style="height:64px"></div>
</div>

<!-- SCRIPTS -->
<script>
  // one kind of commands at a time; a search looks in all of them
  var q = document.getElementById("q"), rows = [].slice.call(document.querySelectorAll("#tb tr")),
      countEl = document.getElementById("count"), emptyEl = document.getElementById("empty"),
      table = document.getElementById("cmds"), tabs = [].slice.call(document.querySelectorAll("#filters a")), cat = "data";
  function apply() {{
    var words = (q.value || "").trim().toLowerCase().split(/\\s+/).filter(Boolean), n = 0, topics = 0,
        kind = tabs.filter(function (t) {{ return t.getAttribute("data-f") === cat; }})[0].getAttribute("data-kind");
    rows.forEach(function (r) {{
      var text = r.getAttribute("data-words"),
          ok = words.length ? words.every(function (w) {{ return text.indexOf(w) >= 0; }})
                            : cat === "all" || r.getAttribute("data-cat") === cat;
      r.style.display = ok ? "" : "none";
      if (ok) {{ n++; if (r.getAttribute("data-cat") === "topics") topics++; }}
    }});
    countEl.textContent = n + (topics === n ? " topic" : " command") + (n === 1 ? "" : "s") + (words.length ? " found, in all the kinds" : " \u00b7 " + kind);
    emptyEl.style.display = n ? "none" : "block";
    table.style.display = n ? "" : "none";
    table.classList.toggle("one", !words.length && cat !== "all");
    tabs.forEach(function (t) {{
      var on = !words.length && t.getAttribute("data-f") === cat;
      t.classList.toggle("on", on);
      if (on) {{ var w = t.parentNode; w.scrollLeft = t.offsetLeft - (w.clientWidth - t.offsetWidth) / 2; }}
    }});
  }}
  function go() {{
    var asked = location.hash.slice(1);
    if (tabs.some(function (t) {{ return t.getAttribute("data-f") === asked; }})) {{ cat = asked; q.value = ""; }}
    apply();
  }}
  document.getElementById("filters").addEventListener("click", function (e) {{
    var t = e.target.closest("a"); if (!t) return;
    e.preventDefault(); history.replaceState(null, "", t.getAttribute("href")); go();
    var top = document.querySelector(".controls").parentNode.offsetTop - 68;
    if (window.scrollY > top) window.scrollTo({{ top: top, behavior: "instant" }});
  }});
  q.addEventListener("input", apply);
  window.addEventListener("hashchange", go);
  go();
</script>
"""
    with open(os.path.join(HERE, "pages", "commands.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    print(f"commands.html: {total} commands, {len(size[TOPICS])} topics")


if __name__ == "__main__":
    main()
