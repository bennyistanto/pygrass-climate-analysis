"""Assemble the public repository (osgeoid/pygrass-climate-analysis) from this private working repository.

Usage: python tools/export_public.py [target folder]   (default ../pygrass-climate-analysis-osgeoid, the clone of
osgeoid/pygrass-climate-analysis next to this repository)

The target is emptied (except a .git folder, if it is a clone) and refilled with what readers and the website
need, and nothing else:

  README.md, .gitignore, .github/      from tools/public/ (the public versions)
  .github/scripts/check_site.py        from tools/check_site.py (run by the publishing workflow)
  LICENSE, config.yml, environment.yml
  _quarto.yml, index.qmd, assets/      the website
  en/, id/                             the chapters (executed), landing pages, sources pages
  src/pgca/*.py                        the helper package every chapter imports

Not exported: tools/, tests/, i18n/, temp/, .claude/, CLAUDE.md, HANDOFF.md.
"""
import os
import shutil
import stat
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT.parent / "pygrass-climate-analysis-osgeoid"

FILES = ["LICENSE", "config.yml", "environment.yml", "_quarto.yml", "index.qmd"]
DIRS = ["assets", "en", "id"]
SKIP = shutil.ignore_patterns("__pycache__", "*.pyc", ".ipynb_checkpoints", ".quarto", "_site")


def remove(path: Path) -> None:
    """Delete a file or folder. OneDrive can hold a lock for a moment while it syncs, so retry a few times."""
    def onexc(func, p, exc):
        os.chmod(p, stat.S_IWRITE)
        func(p)
    for attempt in range(5):
        try:
            shutil.rmtree(path, onexc=onexc) if path.is_dir() else path.unlink()
            return
        except PermissionError:
            if attempt == 4:
                raise
            time.sleep(2)


def main() -> None:
    TARGET.mkdir(parents=True, exist_ok=True)
    for item in TARGET.iterdir():
        if item.name != ".git":
            remove(item)

    for name in FILES:
        shutil.copy2(ROOT / name, TARGET / name)
    for name in DIRS:
        shutil.copytree(ROOT / name, TARGET / name, ignore=SKIP)
    (TARGET / "src/pgca").mkdir(parents=True)
    for f in sorted((ROOT / "src/pgca").glob("*.py")):
        shutil.copy2(f, TARGET / "src/pgca" / f.name)
    shutil.copytree(ROOT / "tools/public", TARGET, dirs_exist_ok=True)
    shutil.copy2(ROOT / "tools/check_site.py", TARGET / ".github/scripts/check_site.py")

    files = sorted(p for p in TARGET.rglob("*") if p.is_file() and ".git" not in p.relative_to(TARGET).parts[:1])
    size = sum(p.stat().st_size for p in files)
    tops = sorted({p.relative_to(TARGET).parts[0] for p in files})
    print(f"exported {len(files)} files, {size / 1e6:.1f} MB, to {TARGET}")
    print("top level:", ", ".join(tops))


if __name__ == "__main__":
    main()
