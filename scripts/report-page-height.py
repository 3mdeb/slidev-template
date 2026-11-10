#!/usr/bin/env python3
"""Estimate how full each page of a Slidev A4 report is.

Works only for documents with `format: report`. It models the report layout
of this theme, theme/styles/report.css: an A4 canvas 794 px wide, padding
120/64/64 px, Montserrat Light 17 px body text with line height 1.5,
Montserrat Bold for bold text and headings, tables at 16 px. Text widths come
from the theme's TTF files through Pillow, so line breaks follow the real
glyph widths. Code blocks do not wrap: a code line wider than the block
scrolls, and the script lists it under its page.

The model covers headings, paragraphs, lists, tables and code blocks. Images,
HTML, Vue components and pages with a layout of their own are outside it.

Usage: report-page-height.py [-v] REPORT.md [PAGE...]
PAGE is a 1-based page number as Slidev counts them, the cover is page 1.
Prints, for each page, the height used, the room left before FULL_PX and the
body lines that room holds (negative means a line must go). The status is:

  over           the page overflows
  check fit      the page is within TOLERANCE_PX of the budget
  full           the page fits, with no room for another line
  check +1 line  the page fits, and is within TOLERANCE_PX of room for one
                 more line
  room           the page fits, and so does at least one more line

A "check" page needs a look in Slidev. With -v the script also lists each
block with its rendered lines: wrapped lines for text, rows for a table. The
constants at the top mirror report.css and are the settings to calibrate
against what Slidev renders.

Needs Pillow (`pip install pillow`).
"""
import re
import sys
from pathlib import Path

try:
    from PIL import ImageFont
except ImportError:
    sys.exit("report-page-height.py needs Pillow: pip install pillow")

FONT_DIR = Path(__file__).resolve().parents[1] / "public/fonts/montserrat"
# Code is drawn in a monospace font whose characters advance by this share of
# the font size, as in Fira Code, the theme's code font.
MONO_ADVANCE = 0.6

PAGE_W, PAGE_H = 794, round(794 * 297 / 210)
PAD_TOP, PAD_SIDE, PAD_BOTTOM = 120, 64, 64
CONTENT_W = PAGE_W - 2 * PAD_SIDE
CONTENT_H = PAGE_H - PAD_TOP - PAD_BOTTOM
# The budget of a full page, in model px, calibrated against rendered report
# pages. A page at FULL_PX keeps a gap of about one line spacing above the
# footer.
FULL_PX = 963
# The model is good to about this many px. A page that close to the budget, or
# to one more line, needs a look in Slidev.
TOLERANCE_PX = 6

BODY_PX, BODY_LH = 17, 1.5
LINE = BODY_PX * BODY_LH
INLINE_CODE_PX = 15
TABLE_PX, TABLE_LH, CELL_PAD_X, CELL_PAD_Y = 16, 1.5, 10, 6
# (font px, line height, margin top, margin bottom) per heading level
HEADINGS = {
    2: (32, 1.3, 0, 0.6 * 32),
    3: (24, 1.3, 1.2 * 24, 0.5 * 24),
    4: (18, 1.5, 1.0 * 18, 0.4 * 18),
}
P_MARGIN = 0.8 * BODY_PX
LIST_INDENT = 1.4 * BODY_PX
# slidev's layouts-base.css: li { margin-left: 1.1em; padding-left: 0.2em }
LI_INSET = 1.3 * BODY_PX
CODE_LH_DEFAULT, CODE_PAD, CODE_MARGIN_TOP = 21, 8, 4
# Code blocks: report.css sets 15 px, a block's --slidev-code-font-size
# overrides it. A block that scrolls keeps CODE_PAD on its left only, so the
# text shows across CONTENT_W - CODE_PAD: 73 characters at 15 px, 84 at 13 px.
CODE_FONT_PX = 15
TABLE_MARGIN = BODY_PX
# slides.css sets a { font-weight: bold }, and "Montserrat Light" has no bold
# face, so the browser draws link text in synthetic bold, wider by about this
# much per glyph. Inline code in a link keeps its width: monospace has a bold
# face with the same advance.
LINK_EXTRA_PX = 1.0

_fonts = {}


def font(kind, px):
    key = (kind, px)
    if key not in _fonts:
        path = {
            "light": FONT_DIR / "Montserrat-Light.ttf",
            "bold": FONT_DIR / "Montserrat-Bold.ttf",
        }[kind]
        _fonts[key] = ImageFont.truetype(str(path), px)
    return _fonts[key]


# Inline Markdown to styled runs

INLINE = re.compile(
    r"`([^`]*)`"                      # code
    r"|\*\*(.+?)\*\*"                 # bold
    r"|\[([^\]]*(?:`[^`]*`[^\]]*)*)\](?:\[[^\]]*\]|\([^)]*\))"  # link
)


def runs(text, base="light"):
    """Split inline Markdown into (style, text) runs."""
    out, pos = [], 0
    for m in INLINE.finditer(text):
        if m.start() > pos:
            out.append((base, text[pos:m.start()]))
        if m.group(1) is not None:
            out.append(("mono", m.group(1)))
        elif m.group(2) is not None:
            out.extend(runs(m.group(2), "bold"))
        else:
            out.extend(runs(m.group(3), "link" if base == "light" else base))
        pos = m.end()
    if pos < len(text):
        out.append((base, text[pos:]))
    return out


# A browser may also break after a hyphen that follows a letter or digit and
# precedes a letter, as in "L10-L20" or "read-only" (Unicode line breaking,
# UAX #14). A hyphen before a digit, as in "-1", gives no break. Inline code
# keeps its hyphens and stays whole.
HYPHEN_BREAK = re.compile(r"(?<=[A-Za-z0-9]-)(?=[A-Za-z])")


def words(text, px, base="light"):
    """Unbreakable segments as (pieces, space_before), pieces being (style,
    text). Segments split at spaces and after hyphens."""
    result, cur, space = [], [], False
    for style, t in runs(text, base):
        parts = t.split(" ")
        for i, part in enumerate(parts):
            if i > 0:
                if cur:
                    result.append((cur, space))
                cur, space = [], True
            segs = [part] if style == "mono" else HYPHEN_BREAK.split(part)
            for j, seg in enumerate(segs):
                if j > 0:
                    if cur:
                        result.append((cur, space))
                    cur, space = [], False
                if seg:
                    cur.append((style, seg))
    if cur:
        result.append((cur, space))
    return result


def piece_w(style, t, px):
    if style == "link":
        return font("light", px).getlength(t) + LINK_EXTRA_PX * len(t)
    if style == "mono":
        return MONO_ADVANCE * round(INLINE_CODE_PX * px / BODY_PX) * len(t)
    return font(style, px).getlength(t)


def word_w(word, px):
    return sum(piece_w(s, t, px) for s, t in word)


def count_lines(text, width, px, base="light"):
    """Greedy line breaking at spaces and after hyphens, as a browser does."""
    ws = words(text, px, base)
    if not ws:
        return 1
    space = font(base, px).getlength(" ")
    lines, used = 1, 0.0
    for w, space_before in ws:
        ww = word_w(w, px)
        gap = space if space_before else 0.0
        if used == 0:
            used = ww
        elif used + gap + ww <= width + 0.5:
            used += gap + ww
        else:
            lines += 1
            used = ww
    return lines


def text_width(text, px, base="light"):
    ws = words(text, px, base)
    space = font(base, px).getlength(" ")
    return (sum(word_w(w, px) for w, _ in ws)
            + space * sum(1 for _, sb in ws[1:] if sb))


def longest_word(text, px, base="light"):
    """The widest text between spaces. Table column widths calibrated with
    this measure, so hyphen breaks stay out of it."""
    longest, cur = 0.0, 0.0
    for w, space_before in words(text, px, base):
        cur = word_w(w, px) + (0.0 if space_before else cur)
        longest = max(longest, cur)
    return longest


# Tables

def table_height(rows, width):
    """Rows of cell texts, the first the header. Auto table layout."""
    ncol = max(len(r) for r in rows)
    rows = [r + [""] * (ncol - len(r)) for r in rows]
    pad = 2 * CELL_PAD_X + 1
    mins = [max(longest_word(r[c], TABLE_PX) for r in rows) + pad
            for c in range(ncol)]
    maxs = [max(text_width(r[c], TABLE_PX) for r in rows) + pad
            for c in range(ncol)]
    if sum(maxs) <= width:
        cols = [m * width / sum(maxs) for m in maxs]
    elif sum(mins) >= width:
        cols = mins
    else:
        extra = width - sum(mins)
        span = sum(maxs) - sum(mins)
        cols = [mn + (mx - mn) * extra / span for mn, mx in zip(mins, maxs)]
    total, per_row = 2, []  # table border
    for r in rows:
        n = max(count_lines(r[c], cols[c] - pad, TABLE_PX) for c in range(ncol))
        per_row.append(n)
        total += n * TABLE_PX * TABLE_LH + 2 * CELL_PAD_Y
    return total, per_row


def split_row(line):
    cells = re.split(r"(?<!\\)\|", line.strip())
    return [c.strip() for c in cells[1:-1]]


# Pages

def split_pages(text):
    """Slidev pages: split at `---` lines outside code fences.

    A `---` that opens a frontmatter block (the next line is `key: value`)
    belongs to the page that follows.
    """
    lines = text.split("\n")
    pages, cur, fence, i = [], [], False, 0
    if lines and lines[0] == "---":  # headmatter of the first page
        j = lines.index("---", 1)
        cur, i = [], j + 1
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            fence = not fence
        if line == "---" and not fence:
            pages.append(cur)
            cur = []
            nxt = lines[i + 1] if i + 1 < len(lines) else ""
            if re.match(r"^[A-Za-z][\w-]*:", nxt):
                j = lines.index("---", i + 1)
                cur = ["<frontmatter>"] + lines[i + 1:j]
                i = j + 1
                continue
        else:
            cur.append(line)
        i += 1
    pages.append(cur)
    return pages


def blocks(lines):
    """Yield (kind, data) blocks of one page."""
    i, n = 0, len(lines)
    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("<!--"):
            while i < n and "-->" not in lines[i]:
                i += 1
            i += 1
            continue
        if re.match(r"^\[[^\]]+\]:\s", line):
            i += 1
            continue
        if line.startswith("```"):
            j = i + 1
            while j < n and not lines[j].startswith("```"):
                j += 1
            m = re.search(r"--slidev-code-font-size:\s*(\d+(?:\.\d+)?)px", line)
            yield "code", (j - i - 1, float(m.group(1)) if m else None,
                           lines[i + 1:j])
            i = j + 1
            continue
        m = re.match(r"^(#{1,6})\s+(.*)", line)
        if m:
            yield "heading", (len(m.group(1)), m.group(2))
            i += 1
            continue
        if line.startswith("|"):
            rows = []
            while i < n and lines[i].startswith("|"):
                row = split_row(lines[i])
                if not all(re.fullmatch(r":?-+:?", c) for c in row):
                    rows.append(row)
                i += 1
            yield "table", rows
            continue
        if re.match(r"^\s*([-*]|\d+\.)\s", line):
            items = []
            while i < n and lines[i].strip():
                m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)", lines[i])
                if m:
                    items.append([len(m.group(1)) // 2, m.group(3)])
                else:
                    items[-1][1] += " " + lines[i].strip()
                i += 1
            yield "list", items
            continue
        para = []
        while i < n and lines[i].strip() and not lines[i].startswith(
                ("```", "|", "#", "<!--")):
            para.append(lines[i].strip())
            i += 1
        yield "para", " ".join(para)


def page_height(lines, verbose=False):
    """Height in px of the page body, with collapsed vertical margins."""
    y, prev_margin, first = 0.0, 0.0, True
    for kind, data in blocks(lines):
        if kind == "heading":
            level, text = data
            if level == 1:
                continue  # the running header is positioned absolutely
            px, lh, mt, mb = HEADINGS.get(level, HEADINGS[4])
            n = count_lines(text, CONTENT_W, px, "bold")
            h, info = n * px * lh, f"h{level} {n} line(s)"
        elif kind == "para":
            mt, mb = 0, P_MARGIN
            n = count_lines(data, CONTENT_W, BODY_PX)
            h, info = n * LINE, f"paragraph {n} line(s)"
        elif kind == "list":
            mt, mb = 0, P_MARGIN
            ns = [count_lines(text, CONTENT_W - (LIST_INDENT + LI_INSET)
                              * (level + 1), BODY_PX) for level, text in data]
            h, info = sum(ns) * LINE, f"list, lines per item {ns}"
        elif kind == "table":
            mt, mb = 0, TABLE_MARGIN
            h, per_row = table_height(data, CONTENT_W)
            info = f"table, lines per row {per_row}"
        elif kind == "code":
            nlines, fpx, _ = data
            mt, mb = CODE_MARGIN_TOP, fpx or 15
            h = nlines * CODE_LH_DEFAULT + 2 * CODE_PAD
            info = f"code block {nlines} line(s)"
        else:
            continue
        y += mt if first else max(prev_margin, mt)
        y += h
        prev_margin, first = mb, False
        if verbose:
            label = data[1] if kind == "heading" else (
                data if kind == "para" else (
                    data[0][1] if kind == "list" else (
                        data[1][0] if kind == "table" and len(data) > 1
                        else "")))
            print(f"      {y:9.0f}  {info:34}  {str(label)[:40]}")
    return y  # the last bottom margin falls in the page padding


def code_fit(px):
    """Characters a code line at px shows without scrolling."""
    return int((CONTENT_W - CODE_PAD) / (MONO_ADVANCE * px))


def wide_code(lines):
    """(line, its length, characters shown) for each code line that scrolls."""
    out = []
    for kind, data in blocks(lines):
        if kind != "code":
            continue
        fit = code_fit(data[1] or CODE_FONT_PX)
        for text in data[2]:
            text = text.expandtabs(8)
            if len(text) > fit:
                out.append((text, len(text), fit))
    return out


def title(lines):
    for kind, data in blocks(lines):
        if kind == "heading" and data[0] > 1:
            return data[1]
    return ""


def doc_format(text):
    """The `format` key of the document's first frontmatter block."""
    lines = text.split("\n")
    if not lines or lines[0] != "---":
        return "slides"
    for line in lines[1:]:
        if line == "---":
            break
        m = re.match(r"^format:\s*[\"']?([\w-]+)", line)
        if m:
            return m.group(1)
    return "slides"


def status(left):
    """How a page with `left` px of room stands against the budget."""
    if left < -TOLERANCE_PX:
        return "over"
    if left < TOLERANCE_PX:
        return "check fit"
    if left < LINE - TOLERANCE_PX:
        return "full"
    if left < LINE + TOLERANCE_PX:
        return "check +1 line"
    return "room"


def main():
    args = sys.argv[1:]
    verbose = "-v" in args
    args = [a for a in args if a != "-v"]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__.strip())
        sys.exit(0 if args else 2)
    path = Path(args[0])
    want = {int(a) for a in args[1:]}
    text = path.read_text()
    fmt = doc_format(text)
    if fmt != "report":
        sys.exit(f"{path} has format '{fmt}': only the report format is "
                 "modelled")
    pages = split_pages(text)
    print(f"content box {CONTENT_W} x {CONTENT_H} px, full page {FULL_PX} px, "
          f"body line {LINE} px")
    print(f"{'page':>4}  {'used [px]':>9}  {'left [px]':>9}  "
          f"{'left [lines]':>12}  {'status':13}  title")
    for no, lines in enumerate(pages, 1):
        if want and no not in want:
            continue
        if lines and lines[0] == "<frontmatter>" or no == 1:
            continue  # cover and other layouts with their own frontmatter
        used = page_height(lines)
        left = FULL_PX - used
        print(f"{no:>4}  {used:9.0f}  {left:9.0f}  {left / LINE:12.1f}  "
              f"{status(left):13}  {title(lines)[:46]}")
        for text, n, fit in wide_code(lines):
            print(f"{'':>4}  code line of {n} chars, {fit} shown: {text[:60]}")
        if verbose:
            page_height(lines, verbose=True)


if __name__ == "__main__":
    main()
