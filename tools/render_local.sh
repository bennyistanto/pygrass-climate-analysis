#!/usr/bin/env bash
# Render the site for a local check, outside OneDrive. Quarto writes its output (_site/) and its cache
# (.quarto/) inside the project, so the site's sources are copied to a build folder and rendered there.
#
# Usage (Git Bash, repo root): bash tools/render_local.sh [build folder]   (default E:/temp/pgca/sitebuild)
# Then open <build folder>/_site/index.html, or serve it: quarto preview --no-render in that folder.
set -euo pipefail
B=${1:-E:/temp/pgca/sitebuild}
mkdir -p "$B"
rm -rf "$B/en" "$B/id" "$B/assets" "$B/src" "$B/_site"
cp -r _quarto.yml index.qmd config.yml environment.yml LICENSE en id assets "$B/"
mkdir -p "$B/src/pgca" && cp src/pgca/*.py "$B/src/pgca/"
cd "$B"
quarto render
echo "site: $B/_site ($(du -sh _site | cut -f1), $(find _site -name '*.html' | wc -l) pages)"
