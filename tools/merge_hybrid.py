"""Freeze a chapter from two runs: the original run for unchanged cells, a newer run for the rest.

Usage: python tools/merge_hybrid.py <generated.ipynb> <old_run.ipynb> <new_run.ipynb> <out.ipynb> [label]

- <generated>: the notebook the builder writes now (source of truth for every cell).
- <new_run>: <generated> executed (e.g. a restart run on the existing mapsets); its code cells must
  match <generated> exactly.
- <old_run>: an earlier executed version (e.g. the clean full run whose numbers the prose quotes).
  Code cells whose source is unchanged since then keep the old outputs. Cells that are new or
  changed take the new run's outputs and get metadata pgca.outputs_from = label.
Used for the preview retrofit (2026-11-29): previews were added as new cells, so the old clean-run
outputs stay valid for every cell that existed before.
"""
import difflib
import hashlib
import json
import sys

import nbformat

gen = nbformat.read(sys.argv[1], as_version=4)
old = nbformat.read(sys.argv[2], as_version=4)
new = nbformat.read(sys.argv[3], as_version=4)
label = sys.argv[5] if len(sys.argv) > 5 else "newer run"

g = [c for c in gen.cells if c.cell_type == "code"]
o = [c for c in old.cells if c.cell_type == "code"]
n = [c for c in new.cells if c.cell_type == "code"]
assert len(g) == len(n), f"{len(g)} generated code cells vs {len(n)} in the new run"
for i, (a, b) in enumerate(zip(g, n)):
    assert a.source == b.source, f"code cell {i} differs from the new run; re-run it"

take_old = {}
sm = difflib.SequenceMatcher(a=[c.source for c in o], b=[c.source for c in g], autojunk=False)
for blk in sm.get_matching_blocks():
    for k in range(blk.size):
        take_old[blk.b + k] = blk.a + k

from_new = []
for i, cell in enumerate(g):
    src = o[take_old[i]] if i in take_old else n[i]
    cell.outputs = src.outputs
    cell.execution_count = src.execution_count
    cell.metadata = dict(src.metadata)
    if i not in take_old:
        cell.metadata["pgca"] = {"outputs_from": label}
        from_new.append(i)
    errors = [x for x in cell.outputs if x.get("output_type") == "error"]
    assert not errors, f"code cell {i} has an error output"

# Front matter for Quarto, as a raw cell at the top: the page title is the chapter heading (the first
# "# " line of the first markdown cell). Without it Quarto titles the page with its file name.
gen.cells = [c for c in gen.cells if not (c.cell_type == "raw" and c.source.startswith("---"))]
first_md = next(c for c in gen.cells if c.cell_type == "markdown")
heading = next(l[2:].strip() for l in first_md.source.splitlines() if l.startswith("# "))
gen.cells.insert(0, nbformat.v4.new_raw_cell("---\ntitle: " + json.dumps(heading, ensure_ascii=False) + "\n---"))

# Stable cell ids: derived from each cell's type and source, so a rebuild that changes nothing writes an
# identical file, and git shows only the cells that really changed (nbformat makes random ids otherwise).
seen = {}
for cell in gen.cells:
    base = hashlib.sha1((cell.cell_type + "\0" + cell.source).encode("utf-8")).hexdigest()[:8]
    seen[base] = seen.get(base, 0) + 1
    cell.id = base if seen[base] == 1 else f"{base}-{seen[base]}"

nbformat.write(gen, sys.argv[4])
print(f"{len(g)} code cells: {len(g) - len(from_new)} from {sys.argv[2]}, {len(from_new)} from {sys.argv[3]}")
print("cells from the new run:", from_new)
