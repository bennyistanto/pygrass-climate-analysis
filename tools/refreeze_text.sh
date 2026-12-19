#!/usr/bin/env bash
# After an edit to a chapter's text only (markdown cells; no code cell changed): rebuild the chapter and
# carry over every output from the current en/ copy, without running anything. Needs no GRASS.
#
# Usage (Git Bash, repo root): bash tools/refreeze_text.sh <N>
# Stops if a code cell changed: then run tools/run_chapter.sh <N> --hybrid instead.
set -euo pipefail
N=$1
P=${PGCA_PYTHON:-/c/Users/benny/miniforge3/envs/climate/python.exe}
TAG=0${N}
EN=$(ls en/${TAG}-*.ipynb)
GEN=temp/gen/$(basename "$EN" .ipynb | tr - _).ipynb
mkdir -p temp/gen temp/runs
"$P" tools/build_ch${TAG}.py "$GEN"
"$P" tools/merge_hybrid.py "$GEN" "$EN" "$EN" "temp/runs/ch${TAG}_refreeze_tmp.ipynb" "text-only rebuild"
mv "temp/runs/ch${TAG}_refreeze_tmp.ipynb" "$EN"
echo "frozen: $EN"
"$P" tools/build_id.py "$N" || echo "Indonesian copy is stale: retranslate the cells named above, then run tools/build_id.py $N"
