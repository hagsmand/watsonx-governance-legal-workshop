#!/usr/bin/env python3
"""Prove that a redesign did not change the workshop content.

Usage:  python3 tools/check_content.py OLD_INDEX.html [NEW_INDEX.html]
        (NEW defaults to ./index.html)

What it compares, old against new
  1. every piece of visible text (whitespace-normalised text nodes, <title>, image alt text),
     once for the whole page and once per section id (welcome, part1 ... facilitator)
  2. every picture (SHA-256 of the embedded image bytes)
  3. the quiz data attributes (right answer index, explanation text)
  4. element ids: every old id must still exist (new ones are allowed)
  5. the same texts in the same order, per section (a difference here is a warning, not an error)

Text inside an element marked data-chrome (interface controls that the redesign adds, such as
"Previous" and "Next") is ignored in the new file. Script and style blocks are ignored in both files.

Exit code 0 = content identical, 1 = something differs.
"""
import base64
import hashlib
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

SECTIONS = ["welcome", "how", "agenda", "safety", "part1", "part2", "part3", "part4", "part5",
            "part6", "part7", "help", "glossary", "score", "facilitator"]
VOID = {"img", "br", "hr", "input", "meta", "link", "source", "wbr", "col"}


class Scan(HTMLParser):
    def __init__(self, ignore_chrome):
        super().__init__(convert_charrefs=True)
        self.ignore_chrome = ignore_chrome
        self.stack = []                 # (tag, is_skip, section_id_or_None)
        self.skip_depth = 0
        self.cur_section = []           # stack of section ids
        self.texts = []                 # (section, text)
        self.alts = []
        self.images = []
        self.ids = []
        self.quiz = []                  # data-correct / data-exp
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        skip = tag in ("script", "style") or (self.ignore_chrome and "data-chrome" in d)
        sec = None
        if "id" in d:
            self.ids.append(d["id"])
            if d["id"] in SECTIONS and tag == "section":
                sec = d["id"]
        if tag == "img":
            if "alt" in d and not self.skip_depth and not skip:
                self.alts.append((self.cur_section[-1] if self.cur_section else "", d["alt"].strip()))
            src = d.get("src", "")
            m = re.match(r"data:image/[a-z0-9.+-]+;base64,(.*)", src, re.S)
            if m and not self.skip_depth and not skip:
                self.images.append(hashlib.sha256(base64.b64decode(m.group(1))).hexdigest())
        if "data-correct" in d and not self.skip_depth and not skip:
            self.quiz.append(("correct", d["data-correct"]))
        if "data-exp" in d and not self.skip_depth and not skip:
            self.quiz.append(("exp", " ".join(d["data-exp"].split())))
        if tag in VOID:
            return
        self.stack.append((tag, skip, sec))
        if skip:
            self.skip_depth += 1
        if sec:
            self.cur_section.append(sec)
        if tag == "title":
            self.in_title = True

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        while self.stack:
            t, skip, sec = self.stack.pop()
            if skip:
                self.skip_depth -= 1
            if sec:
                self.cur_section.pop()
            if t == tag:
                break
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.skip_depth:
            return
        t = " ".join(data.split())
        if not t:
            return
        sec = self.cur_section[-1] if self.cur_section else ("title" if self.in_title else "")
        self.texts.append((sec, t))


def scan(path, ignore_chrome):
    s = Scan(ignore_chrome)
    s.feed(Path(path).read_text(encoding="utf-8"))
    return s


def show(items, limit=8):
    out = []
    for text, n in items[:limit]:
        out.append("    %s%s" % (repr(text[:110]), " x%d" % n if n > 1 else ""))
    if len(items) > limit:
        out.append("    ... and %d more" % (len(items) - limit))
    return "\n".join(out)


def diff(label, a, b):
    ca, cb = Counter(a), Counter(b)
    missing = sorted((ca - cb).items())
    extra = sorted((cb - ca).items())
    if not missing and not extra:
        return 0
    print("FAIL %s" % label)
    if missing:
        print("  in old, missing in new (%d):" % sum(n for _, n in missing))
        print(show(missing))
    if extra:
        print("  in new, not in old (%d):" % sum(n for _, n in extra))
        print(show(extra))
    return 1


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    old_path = sys.argv[1]
    new_path = sys.argv[2] if len(sys.argv) > 2 else str(Path(__file__).resolve().parent.parent / "index.html")
    old, new = scan(old_path, False), scan(new_path, True)
    bad = 0

    bad += diff("whole page text", [t for _, t in old.texts], [t for _, t in new.texts])
    bad += diff("image alt text", [t for _, t in old.alts], [t for _, t in new.alts])
    bad += diff("pictures (byte hash)", old.images, new.images)
    bad += diff("quiz data (right answers, explanations)", old.quiz, new.quiz)

    for sec in SECTIONS + ["title", ""]:
        o = [t for s, t in old.texts if s == sec]
        n = [t for s, t in new.texts if s == sec]
        if sec == "" and not o:
            continue
        bad += diff("section %r text" % (sec or "outside any section"), o, n)

    lost = sorted(set(old.ids) - set(new.ids))
    if lost:
        bad += 1
        print("FAIL ids that exist in old but not in new: %s" % lost)

    # order, per section (warning only)
    warn = []
    for sec in SECTIONS:
        o = [t for s, t in old.texts if s == sec]
        n = [t for s, t in new.texts if s == sec]
        if o != n and Counter(o) == Counter(n):
            warn.append(sec)
    if warn:
        print("WARN same words, different order in: %s" % ", ".join(warn))

    print("old: %d text pieces, %d pictures, %d quiz attributes | new: %d, %d, %d" % (
        len(old.texts), len(old.images), len(old.quiz), len(new.texts), len(new.images), len(new.quiz)))
    if bad:
        print("CONTENT CHECK FAILED (%d problem%s)" % (bad, "" if bad == 1 else "s"))
        sys.exit(1)
    print("CONTENT CHECK PASSED: text, alt text, pictures, quiz data and ids are the same%s" %
          ("" if not warn else " (order differs, see WARN)"))


if __name__ == "__main__":
    main()
