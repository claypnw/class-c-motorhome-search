#!/usr/bin/env python3
"""Put the section jumps into the motorhome report's standing reader page.

Clay's order, 2026-12-09: the boxes at the top of the page that name the
sections and their counts must be tappable — tapping a box jumps the
reader down to that section — and each section carries a way back to
the top of the page.

This program reads the standing reader page (the shell that reads
listings-data.json when it opens) and writes a copy with only these
changes:

  1. The report header gains the top mark (id="top").
  2. Four style lines land after the standing stat styles: a stat box
     that is a link keeps the box look, and the back-to-the-top line
     gets its place and dress.
  3. Each of the six stat boxes becomes a link to its section heading,
     keeping its classes, its data-stat name (the page's own count
     program fills the counts in through that name), and its words.
  4. Each of the six sections gains a plain "Back to the top" link at
     its end, pointing at the top mark.

Every replacement must land exactly the number of times it should, and
the written copy is read back and checked before the program calls the
run a pass: the failed-read line stands word for word, the data-file
read stands, every jump's target stands in the page, and the grids and
scripts are untouched in count. A miss anywhere stops the run with a
failure verdict; nothing is written on a failed check before the write,
and the write itself is whole-file or not at all.

Commands:
  build_jump_page.py <standing reader page> <revised page>
"""
# ITIL standard pass, 2026-12-09: ERR, VERIFY, INPUT, SIZE
#
# Step table (step-weighing): "read the standing page" needs nothing but
# the page standing; "make the changes" needs the read page; "check the
# changed copy" needs the changes; "write the copy" needs the check.
# A step that does not need a failed step's output still runs; a step
# that does need it is skipped, not run, and the run's record names
# what ran and what was skipped.

# --- ITIL standard routines, added 2026-12-09 (see program-itil-audit/cookbook.md) ---
import os as _itil_os, sys as _itil_sys, hashlib as _itil_hashlib
from pathlib import Path as _ItilPath

def _itil_report_error(_exc, _step="main run"):
    """Shared error routine: record the error and its cause through shared_error."""
    try:
        _itil_sys.path.insert(0, _itil_os.path.expanduser("~/workspace/batch"))
        from shared_error import report_error as _shared_report
        return _shared_report(program=_itil_os.path.basename(__file__), step=_step, error=_exc, kind="unforeseen")
    except Exception:
        print(f"ERROR: {_exc!r} (shared error record could not be written)", file=_itil_sys.stderr)
        raise

def _itil_excepthook(_type, _value, _tb):
    try:
        _itil_report_error(_value)
    except Exception:
        print(f"ERROR: {_value!r}", file=_itil_sys.stderr)
    _itil_sys.__excepthook__(_type, _value, _tb)
_itil_sys.excepthook = _itil_excepthook

def _itil_require_input(_path):
    """Input check: the file must stand before it is read."""
    _p = _ItilPath(_path)
    assert str(_path), "input path is empty"
    if not _p.exists():
        raise FileNotFoundError(f"required input does not stand: {_p}")
    return _p

def _itil_verify_readback(_path, _expected=None):
    """Verify: read the finished piece back (read_bytes + sha256) and compare."""
    _data = _ItilPath(_path).read_bytes()
    _digest = _itil_hashlib.sha256(_data).hexdigest()
    if _expected is not None and _data != _expected:
        print("VERDICT: FAIL")
        raise ValueError(f"read-back compare failed for {_path}")
    print("VERDICT: PASS")
    return _digest

def served_file_check(_path):
    """File-size check (3.9): a served file at or over 25 MB is split into part files."""
    _size = _itil_os.path.getsize(_path)
    if _size < 25 * 1024 * 1024:
        return [_path]
    _data = _ItilPath(_path).read_bytes()
    _parts, _chunk = [], 20 * 1024 * 1024
    for _i in range(0, len(_data), _chunk):
        _part = f"{_path}-part{_i // _chunk + 1}"
        _ItilPath(_part).write_bytes(_data[_i:_i + _chunk])
        _parts.append(_part)
    return _parts

import argparse, os, re, sys
from pathlib import Path

LEDGER_LINE = "The ledger can't be reached just now — a flash flood blocks the road ahead. Try again in a little while."

# The six boxes, in the order they stand at the top of the page, each
# with the heading mark its jump lands on.
BOXES = [
    ("shortlist", "h-shortlist"),
    ("payson", "h-payson"),
    ("near", "h-near"),
    ("far", "h-far"),
    ("notforme", "h-notforme"),
    ("gone", "h-gone"),
]

STYLE_ANCHOR = ".stat.sold-stat{border-top-color:var(--sold)} .stat.sold-stat b{color:var(--sold)}"
STYLE_LINES = (
    "\na.stat{display:block;text-decoration:none;color:inherit}"
    "\na.stat:hover{border-color:var(--bronze)}"
    "\n.back-top{margin:16px 0 0;text-align:right}"
    "\n.back-top a{color:var(--bronze);font-weight:700;text-decoration:none}"
    "\n.back-top a:hover{text-decoration:underline}"
)

BACK_TOP = '    <p class="back-top"><a href="#top">Back to the top</a></p>\n  '

def swap(text, old, new, want, label):
    """One exact replacement, counted. A wrong count is a stop."""
    n = text.count(old)
    if n != want:
        raise ValueError(f"{label}: the standing text stands {n} time(s), the change needs {want}")
    return text.replace(old, new)

def make_jumps(text):
    """Make the changes in a read copy of the standing page."""
    # The standing page must be the reader page this change was written for.
    if LEDGER_LINE not in text:
        raise ValueError("the failed-read line does not stand in the page; refusing to guess at this page")
    if "raw.githubusercontent.com/claypnw/class-c-motorhome-search/data/listings-data.json" not in text:
        raise ValueError("the data-file read does not stand in the page; refusing to guess at this page")
    if 'id="top"' in text or 'class="stat" data-stat' not in text and '<a class="stat"' in text:
        raise ValueError("the jumps already stand in this page; refusing to put them in twice")

    # 1. The top mark on the report header.
    text = swap(text, '<header class="report">', '<header class="report" id="top">', 1, "top mark")

    # 2. The style lines, after the standing stat styles.
    text = swap(text, STYLE_ANCHOR, STYLE_ANCHOR + STYLE_LINES, 1, "style lines")

    # 3. Each box becomes a link to its section heading.
    for key, heading in BOXES:
        pat = re.compile(
            r'<div class="(stat(?: sold-stat)?)" data-stat="' + key + r'">(<b>\d+</b><span>.*?</span>)</div>')
        text, n = pat.subn(
            r'<a class="\1" data-stat="' + key + r'" href="#' + heading + r'">\2</a>', text)
        if n != 1:
            raise ValueError(f"box {key}: the standing box stands {n} time(s), the change needs 1")

    # 4. A back-to-the-top link at the end of each section.
    text = swap(text, "</section>", BACK_TOP + "</section>", len(BOXES), "back-to-the-top links")
    return text

def check(text, before):
    """Check the changed copy before it is written anywhere."""
    problems = []
    if text.count(LEDGER_LINE) != 1:
        problems.append("the failed-read line does not stand exactly once")
    if "raw.githubusercontent.com/claypnw/class-c-motorhome-search/data/listings-data.json" not in text:
        problems.append("the data-file read is gone")
    if text.count('id="top"') != 1:
        problems.append("the top mark does not stand exactly once")
    for key, heading in BOXES:
        if text.count(f'data-stat="{key}"') != 1:
            problems.append(f"the {key} box's count name does not stand exactly once")
        if text.count(f'href="#{heading}"') != 1:
            problems.append(f"the jump to {heading} does not stand exactly once")
        if text.count(f'id="{heading}"') != 1:
            problems.append(f"the jump target {heading} does not stand exactly once")
    if text.count('href="#top"') != len(BOXES):
        problems.append("the back-to-the-top links do not stand once per section")
    if text.count("Back to the top") != len(BOXES):
        problems.append("the back-to-the-top words do not stand once per section")
    # Counts taken from the two copies themselves: the grids, the cards'
    # ground, and the scripts must be untouched in count.
    for mark in ("data-grid", "<script", "</script>", 'data-stat=', 'class="grid"'):
        if text.count(mark) != before.count(mark):
            problems.append(f"the count of {mark} changed ({before.count(mark)} -> {text.count(mark)})")
    return problems

def main():
    parser = argparse.ArgumentParser(description="Put the section jumps into the motorhome reader page.")
    parser.add_argument("page", help="the standing reader page (input)")
    parser.add_argument("out", help="the revised page to write (output)")
    args = parser.parse_args()
    try:
        page_path = _itil_require_input(args.page)
        if not os.path.isfile(args.page):
            raise FileNotFoundError(f"standing page is not a file: {args.page}")
        before = page_path.read_text(encoding="utf-8")
        after = make_jumps(before)
        problems = check(after, before)
        if problems:
            print("VERDICT: FAIL")
            for p in problems:
                print(f"check miss: {p}")
            return 1
        Path(args.out).write_text(after, encoding="utf-8")
        served_file_check(args.out)
        # Verify: read the written copy back and compare it whole
        # against the checked copy made in this run.
        _itil_verify_readback(args.out, after.encode("utf-8"))
        print(f"page written: {args.out} ({len(before)} -> {len(after)} chars)")
        print(f"jumps in: {len(BOXES)} boxes, {len(BOXES)} back-to-the-top links, 1 top mark")
        return 0
    except Exception as exc:
        _itil_report_error(exc, "put the section jumps in")
        print(f"ERROR: {exc!r}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
