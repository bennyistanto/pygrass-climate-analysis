#!/usr/bin/env bash
# Build, lint, execute and freeze one English chapter into en/, then rebuild its Indonesian copy.
#
# Usage (Git Bash, repo root):
#   bash tools/run_chapter.sh <N>            freeze = the new run as it is (a clean run: delete the
#                                            chapter's mapset and outputs first)
#   bash tools/run_chapter.sh <N> --hybrid   freeze = hybrid: code cells unchanged since the current
#                                            en/ copy keep its outputs; new or changed cells take the
#                                            new run's (tools/merge_hybrid.py)
# Needs GRASS and the data (see README). Chapters 3 and 4 were frozen from full runs (run_full: true).
# Intermediate files go to temp/gen and temp/runs, both ignored by git.
set -euo pipefail
N=$1; MODE=${2:-}
P=${PGCA_PYTHON:-/c/Users/benny/miniforge3/envs/climate/python.exe}
TAG=0${N}
GEN=$(ls temp/gen/${TAG}_*.ipynb 2>/dev/null || true)
[[ -n "$GEN" ]] || GEN=temp/gen/$(basename "$(ls en/${TAG}-*.ipynb)" .ipynb | tr - _).ipynb
EN=en/$(basename "$GEN" .ipynb | tr _ -).ipynb
R=temp/runs
mkdir -p temp/gen "$R"

"$P" tools/build_ch${TAG}.py "$GEN"
cp "$GEN" "$R/ch${TAG}_input.ipynb"
t0=$(date +%s)
"$P" -m jupyter nbconvert --to notebook --execute "$R/ch${TAG}_input.ipynb" --output "ch${TAG}_executed.ipynb" \
    --output-dir "$R" --ExecutePreprocessor.timeout=7200 > "$R/ch${TAG}_run.log" 2>&1
echo "executed in $(( $(date +%s) - t0 )) s"
# Both modes go through merge_hybrid.py, which also gives every cell a stable id.
OLD="$R/ch${TAG}_executed.ipynb"
[[ "$MODE" == "--hybrid" && -f "$EN" ]] && OLD="$EN"
"$P" tools/merge_hybrid.py "$GEN" "$OLD" "$R/ch${TAG}_executed.ipynb" "$R/ch${TAG}_frozen_tmp.ipynb" "run of $(date +%F)"
mv "$R/ch${TAG}_frozen_tmp.ipynb" "$EN"
echo "frozen: $EN"
"$P" tools/build_id.py "$N" || echo "Indonesian copy is stale: retranslate the cells named above, then run tools/build_id.py $N"
