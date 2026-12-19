"""Compare each translated markdown cell with its English cell: numbers, links, inline code, code blocks.

Usage: python tools/check_id.py N
Reports per cell what is in one and not the other. Numbers are compared after removing thousands
separators (English 28,980 and Indonesian 28 980 both become 28980). Exit 1 if anything differs.
"""
import re
import sys
from collections import Counter
from pathlib import Path

import nbformat

ROOT = Path(__file__).resolve().parents[1]
n = int(sys.argv[1])
name = next((ROOT / "en").glob(f"{n:02d}-*.ipynb")).name
en = [c.source for c in nbformat.read(ROOT / "en" / name, as_version=4).cells if c.cell_type == "markdown"]
idn = [c.source for c in nbformat.read(ROOT / "id" / name, as_version=4).cells if c.cell_type == "markdown"]
assert len(en) == len(idn)

FENCE = re.compile(r"```.*?```", re.S)
CODE = re.compile(r"`[^`\n]+`")
LINK = re.compile(r"\]\(([^)\s]+)\)|<(https?://[^>]+)>")
NUM = re.compile(r"(?<![\w.])-?\d{1,3}(?:[, ]\d{3})+(?![\d])|(?<![\w.])-?\d+(?:\.\d+)?")


def parts(text: str, shift: bool = False):
    fences = FENCE.findall(text)
    rest = FENCE.sub(" ", text)
    codes = CODE.findall(rest)
    rest = CODE.sub(" ", rest)
    links = [a or b for a, b in LINK.findall(rest)]
    if shift:
        links = [l.replace("../../", "../", 1) if l.startswith("../../") else l for l in links]
    rest = LINK.sub(" ", rest)
    nums = [re.sub(r"[, ]", "", x) for x in NUM.findall(rest)]
    return {"code blocks": Counter(fences), "inline code": Counter(codes), "links": Counter(links), "numbers": Counter(nums)}


bad = 0
for k, (e, i) in enumerate(zip(en, idn)):
    pe, pi = parts(e), parts(i)
    for key in pe:
        miss, extra = pe[key] - pi[key], pi[key] - pe[key]
        if miss or extra:
            bad += 1
            print(f"md {k} {key}: missing {dict(miss)} extra {dict(extra)}")
print(f"chapter {n}: {len(en)} cells, {bad} differences")
sys.exit(1 if bad else 0)
