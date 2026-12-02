#!/usr/bin/env python3
"""Build index.html from src/ and images/.   Usage:  python3 build.py

Inputs
  src/workshop.html   page text. Custom tags:
                        <fig id=".." title=".." alt="..">  <k l="A|B|X">key text</k> ... </fig>
                        <steps><s>step text</s> ...</steps>      (numbered 1..N again in every part)
                        {{quiz N}}  {{answers}}  {{css}}  {{js}}  {{version}}
  src/style.css, src/app.js, src/quizzes.json
  images/*.webp       one picture per <fig id>, already carrying its red numbers / green letters / black crosses
  images/markers.json written by the capture toolkit: which marker labels each picture carries

Output
  index.html          one self-contained file (pictures are inlined), opens in any browser, no server needed.

The build stops with an error if the red numbers on the pictures do not match the numbered steps.
"""
import base64
import html
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC, IMG = ROOT / "src", ROOT / "images"
VERSION = "9.2.1.1"          # shown in Help > About on the lab console
LETTER = re.compile(r"^[A-Z]$")


def fail(msg):
    sys.exit("BUILD ERROR: " + msg)


def esc(s):
    return html.escape(s, quote=True)


# ---------------------------------------------------------------- figures
markers = json.loads((IMG / "markers.json").read_text(encoding="utf-8"))["figs"]
FIG_RE = re.compile(r'<fig\s+id="([^"]+)"\s+title="([^"]*)"\s+alt="([^"]*)"\s*>(.*?)</fig>', re.S)
KEY_RE = re.compile(r'<k\s+l="([A-Z])">(.*?)</k>', re.S)
used_figs = []
red_by_part = {}      # part -> red numbers in page order


def fig_label(fid):
    m = re.match(r"p(\d+)-(\d+)-", fid)
    if not m:
        fail("bad figure id " + fid)
    part, n = int(m.group(1)), int(m.group(2))
    return ("Safety picture" if part == 0 else "Figure %d.%d" % (part, n)), part


def render_fig(m):
    fid, title, alt, body = m.group(1), m.group(2), m.group(3), m.group(4)
    if fid not in markers:
        fail("figure %s is not in images/markers.json" % fid)
    path = IMG / (fid + ".webp")
    if not path.exists():
        fail("missing picture " + str(path))
    meta = markers[fid]
    label, part = fig_label(fid)
    if meta["part"] != part:
        fail("figure %s is filed under part %s in markers.json" % (fid, meta["part"]))
    used_figs.append(fid)

    # red numbers: record in page order
    for lab in meta["labels"]:
        if lab.isdigit():
            red_by_part.setdefault(part, []).append(int(lab))

    # the key must list the non-numbered markers of this picture, in the same order
    on_picture = [l for l in meta["labels"] if not l.isdigit()]
    keys = KEY_RE.findall(body)
    if [k[0] for k in keys] != on_picture:
        fail("figure %s: picture carries %s but the key lists %s" % (fid, on_picture, [k[0] for k in keys]))

    items = []
    for lab, text in keys:
        cls = "x" if lab == "X" else "l"
        sym = "x" if lab == "X" else lab
        items.append('<li><span class="m %s">%s</span><span>%s</span></li>' % (cls, sym, text.strip()))
    key_html = '<ul class="key">%s</ul>' % "".join(items) if items else ""

    data = base64.b64encode(path.read_bytes()).decode("ascii")
    narrow = ' class="narrow"' if meta.get("w", 1500) <= 1100 and meta.get("h", 0) > 900 else ""
    return (
        '<figure id="fig-%s"%s>\n'
        '  <div class="frame"><img src="data:image/webp;base64,%s" width="%d" height="%d" alt="%s" loading="lazy"></div>\n'
        '  <figcaption><b class="fn">%s.</b> %s%s</figcaption>\n'
        '</figure>'
    ) % (fid, narrow, data, meta["w"], meta["h"], esc(alt), label, esc(title), key_html)


# ---------------------------------------------------------------- steps
PART_OPEN = re.compile(r'<section id="part(\d)"[^>]*>')
STEPS_RE = re.compile(r"<steps>(.*?)</steps>", re.S)
STEP_RE = re.compile(r"<s>(.*?)</s>", re.S)
step_count = {}


def number_steps(text):
    out, pos, part, n = [], 0, 0, 0
    tokens = sorted(
        [(m.start(), "part", m) for m in PART_OPEN.finditer(text)]
        + [(m.start(), "steps", m) for m in STEPS_RE.finditer(text)]
    )
    for start, kind, m in tokens:
        out.append(text[pos:start])
        if kind == "part":
            part, n = int(m.group(1)), 0
            out.append(m.group(0))
        else:
            if part == 0:
                fail("<steps> outside a part")
            lis = []
            for s in STEP_RE.findall(m.group(1)):
                n += 1
                lis.append('<li data-n="%d">%s</li>' % (n, s.strip()))
            step_count[part] = n
            out.append('<ol class="steps">\n%s\n</ol>' % "\n".join(lis))
        pos = m.end()
    out.append(text[pos:])
    return "".join(out)


# ---------------------------------------------------------------- stages, units, pager
SECTION_RE = re.compile(r'(<section id="([a-z0-9]+)" class="page[^"]*">)(.*?)(</section>)', re.S)
UNIT_RE = re.compile(r'(<ol class="steps">(?:(?!</ol>).)*</ol>)\s*(<figure id="[^"]*"[^>]*>.*?</figure>)', re.S)
unit_count = {}
stage_count = {}


def make_unit(m):
    ol, fig = m.group(1), m.group(2)
    n = ol.count("<li ")
    side = 'class="narrow"' in fig.split(">")[0]      # square menu pictures sit beside their steps on wide windows
    cls = "unit" + (" side" if side else "") + (" pin" if n <= 2 else "")
    return '<div class="%s">\n%s\n%s\n</div>' % (cls, ol, fig)


def stage_parts(page):
    """Parts 1-6: every h3 up to the 'You should see' box becomes a .stage; a step list and the
    picture right after it become one .unit. Nothing is added, removed or reworded."""
    def one(m):
        head, pid, inner, tail = m.groups()
        if not re.fullmatch(r"part[1-6]", pid):
            return m.group(0)
        i, j = inner.index("<h3>"), inner.index('<div class="callout good">')
        before, mid, after = inner[:i], inner[i:j], inner[j:]
        chunks = [c for c in re.split(r"(?=<h3>)", mid) if c.strip()]
        out = []
        for c in chunks:
            c, k = UNIT_RE.subn(make_unit, c)
            unit_count[pid] = unit_count.get(pid, 0) + k
            out.append('<div class="stage">\n%s</div>\n' % c)
        stage_count[pid] = len(chunks)
        return head + before + "\n".join(out) + after + tail
    return SECTION_RE.sub(one, page)


def page_title(inner):
    m = re.search(r"<h[12][^>]*>(.*?)</h[12]>", inner, re.S)
    return re.sub(r"<span.*?</span>", "", m.group(1), flags=re.S).strip()


def add_pager(page):
    secs = [(m.group(2), page_title(m.group(3))) for m in SECTION_RE.finditer(page)]
    order = {sid: k for k, (sid, _) in enumerate(secs)}

    def one(m):
        head, sid, inner, tail = m.groups()
        k = order[sid]
        links = []
        if k > 0:
            links.append('<a class="prev" href="#%s"><span class="dir">Previous</span><span class="to">%s</span></a>' % (secs[k - 1][0], secs[k - 1][1]))
        if k < len(secs) - 1:
            links.append('<a class="next" href="#%s"><span class="dir">Next</span><span class="to">%s</span></a>' % (secs[k + 1][0], secs[k + 1][1]))
        nav = '<nav class="pager" data-chrome aria-label="Previous and next page">%s</nav>\n' % "".join(links)
        return head + inner + nav + tail
    return SECTION_RE.sub(one, page), [s for s, _ in secs]


# ---------------------------------------------------------------- quizzes
quizzes = json.loads((SRC / "quizzes.json").read_text(encoding="utf-8"))


def render_quiz(n):
    q = quizzes.get(str(n))
    if not q or len(q["questions"]) != 5:
        fail("part %s needs exactly 5 quiz questions" % n)
    parts = [
        '<div class="quiz" data-part="%d">' % n,
        "<h3>Quick quiz: Part %d (5 questions)</h3>" % n,
        '<p class="qintro">Click one answer. You see right or wrong straight away. You can pick only once per question.</p>',
    ]
    for i, item in enumerate(q["questions"], 1):
        opts = item["options"]
        if len(opts) != 4 or not 0 <= item["correct"] < 4:
            fail("quiz %s question %d is malformed" % (n, i))
        parts.append('<div class="q" data-correct="%d">' % item["correct"])
        parts.append('<p class="qtext"><b>%d.</b> %s</p>' % (i, esc(item["q"])))
        parts.append('<div class="opts">')
        for j, o in enumerate(opts):
            parts.append('<button type="button" class="opt" data-i="%d">%s</button>' % (j, esc(o)))
        parts.append("</div>")
        parts.append('<div class="fb" hidden data-exp="%s"></div>' % esc(item["why"]))
        parts.append("</div>")
    parts.append('<div class="qscore" hidden></div>')
    parts.append('<button type="button" class="retry" hidden>Try this quiz again</button>')
    parts.append("</div>")
    return "\n".join(parts)


def render_answers():
    rows = []
    for n in sorted(quizzes, key=int):
        for i, item in enumerate(quizzes[n]["questions"], 1):
            rows.append(
                "<tr><td>%s.%d</td><td>%s</td><td>%s</td></tr>"
                % (n, i, esc(item["q"]), esc(item["options"][item["correct"]]))
            )
    return (
        "<details><summary>Show the answer key (35 questions)</summary>"
        '<table><tr><th style="width:8%">Q</th><th>Question</th><th style="width:34%">Right answer</th></tr>'
        + "".join(rows)
        + "</table></details>"
    )


# ---------------------------------------------------------------- assemble
def build():
    page = (SRC / "workshop.html").read_text(encoding="utf-8")

    page = number_steps(page)
    page = FIG_RE.sub(render_fig, page)
    page = stage_parts(page)
    page, page_ids = add_pager(page)
    page = re.sub(r"\{\{quiz (\d)\}\}", lambda m: render_quiz(int(m.group(1))), page)
    page = page.replace("{{answers}}", render_answers())
    page = page.replace("{{version}}", VERSION)
    css = (SRC / "style.css").read_text(encoding="utf-8").strip()
    for w in (400, 600, 800):
        css = css.replace("{{font-%d}}" % w, base64.b64encode((SRC / "fonts" / ("atkinson-%d.woff2" % w)).read_bytes()).decode("ascii"))
    page = page.replace("{{css}}", css)
    page = page.replace("{{js}}", (SRC / "app.js").read_text(encoding="utf-8").strip())

    # ---- checks ----
    left = re.findall(r"\{\{[^}]*\}\}", page)
    if left:
        fail("unreplaced placeholders: %s" % left[:5])
    if re.search(r"<(fig|steps|s|k)[\s>]", page):
        fail("a custom tag was not converted")

    unused = sorted(set(markers) - set(used_figs))
    if unused:
        fail("pictures in markers.json that the page never uses: %s" % unused)

    for part in range(1, 7):
        seq = red_by_part.get(part, [])
        want = list(range(1, step_count.get(part, 0) + 1))
        if seq != want:
            fail("part %d: red numbers on the pictures are %s but the page has %d steps (%s)" % (part, seq, step_count.get(part, 0), want))
    if step_count.get(7):
        fail("part 7 should have no click steps")

    # every section is exactly one page, and every part has its stages and picture units
    if len(page_ids) != 15 or len(set(page_ids)) != 15:
        fail("expected 15 pages, found %s" % page_ids)
    if page.count('<section ') != 15:
        fail("a <section> is not a page")
    for pid in ["part%d" % i for i in range(1, 7)]:
        if not stage_count.get(pid) or not unit_count.get(pid):
            fail("%s has no stages or no step+picture units" % pid)
    loose = len(re.findall(r'<ol class="steps">', page)) - page.count('<div class="unit')
    if loose:
        fail("%d step lists are not paired with a picture" % loose)

    ids, anchors = [], []

    class P(HTMLParser):
        def handle_starttag(self, tag, attrs):
            d = dict(attrs)
            if "id" in d:
                ids.append(d["id"])
            if tag == "a" and d.get("href", "").startswith("#"):
                anchors.append(d["href"][1:])

    P().feed(page)
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        fail("duplicate ids: %s" % dup)
    missing = sorted(set(anchors) - set(ids))
    if missing:
        fail("links to missing anchors: %s" % missing)

    out = ROOT / "index.html"
    out.write_text(page, encoding="utf-8")
    total_q = page.count('class="q"')
    print("wrote %s  (%.2f MB)" % (out.name, out.stat().st_size / 1e6))
    print("pictures: %d | click steps per part: %s | quiz questions: %d" % (len(used_figs), step_count, total_q))
    print("pages: %d | stages per part: %s | step+picture units: %s" % (len(page_ids), {k[-1]: v for k, v in stage_count.items()}, {k[-1]: v for k, v in unit_count.items()}))


if __name__ == "__main__":
    build()
