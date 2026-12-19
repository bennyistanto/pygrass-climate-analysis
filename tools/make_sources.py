"""Generate the sources pages en/sources.qmd and id/sources.qmd from the project's source ledger.

Usage: python tools/make_sources.py

The ledger (.claude/skills/grass-climate/references/facts-ledger.md) is kept outside the published
repository. It records, for every fact or number used in the chapters that a chapter cell does not
produce itself, how it was measured or where it was read. The chapters cite it as "ledger C113";
assets/ledger-links.lua links each such citation to the matching row here.

What changes on the way to the page:
- each row ID gets an anchor (C113 -> #c113);
- the ledger's instructions to its maintainers are replaced by a short note for readers;
- the author's home folder in Windows paths is shown as <you>.
The facts, statuses and sources are copied as they are, in English on both pages.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / ".claude/skills/grass-climate/references/facts-ledger.md"

INTRO = {
    "en": {
        "title": "Sources and measurements",
        "text": """Every number and fact in the chapters comes either from a cell output in the same chapter or from a row
of this table. A chapter that writes "ledger C113" points to row C113 below.

Each row has a status:

- **MEASURED**: computed for this series; the row names the command, script or notebook run.
- **CITED**: read in a primary source on the date given; the row links to it.
- **VERIFY**: believed but not yet confirmed. The chapters do not rely on these rows.

Paths such as `E:/temp/...` are folders on the author's machine where a measurement was made, and some
rows name working scripts that are not part of this repository. The table is in English on both language
versions of this page.""",
    },
    "id": {
        "title": "Sumber dan pengukuran",
        "text": """Setiap angka dan fakta dalam bab-bab tutorial berasal dari keluaran sel di bab yang sama atau dari salah
satu baris tabel ini. Bab yang menulis "ledger C113" merujuk ke baris C113 di bawah.

Setiap baris memiliki status:

- **MEASURED**: dihitung untuk seri ini; baris itu menyebutkan perintah, skrip, atau eksekusi notebook yang dipakai.
- **CITED**: dibaca dari sumber primer pada tanggal yang tercantum; baris itu menautkannya.
- **VERIFY**: diyakini benar tetapi belum dikonfirmasi. Bab-bab tutorial tidak bergantung pada baris ini.

Path seperti `E:/temp/...` adalah folder di mesin penulis tempat pengukuran dilakukan, dan beberapa baris
menyebutkan skrip kerja yang tidak termasuk dalam repositori ini. Tabel ini berbahasa Inggris di kedua
versi bahasa halaman ini.""",
    },
}


def body() -> tuple[str, int]:
    text = LEDGER.read_text(encoding="utf-8")
    start = text.index("\n## ")            # drop the title and the maintainers' instructions
    text = text[start + 1:]
    text = re.sub(r"C:[\\/]+Users[\\/]+[^\\/ `]+", r"C:\\Users\\<you>", text)
    rows = 0
    out = []
    for line in text.splitlines():
        m = re.match(r"^\| ([A-E]\d+) \|", line)
        if m:
            rid = m.group(1)
            line = f"| []{{#{rid.lower()}}}{rid} |" + line[m.end():]
            rows += 1
        elif line.strip() == "|---|---|---|---|":
            # dash counts set the column widths Quarto writes for a wide table: ID, Fact, Status, Source
            line = "|" + "|".join("-" * w for w in (6, 50, 18, 26)) + "|"
        out.append(line)
    return "\n".join(out) + "\n", rows


def main() -> None:
    table, rows = body()
    for lang, intro in INTRO.items():
        page = (f'---\ntitle: "{intro["title"]}"\ntoc: true\ntoc-depth: 2\nbody-classes: sources-page\n'
                f"# Generated from the maintainer's source ledger. Do not edit by hand.\n---\n\n"
                f"# {intro['title']}\n\n{intro['text']}\n\n{table}")
        dest = ROOT / lang / "sources.qmd"
        dest.write_text(page, encoding="utf-8")
        print(f"wrote {dest.relative_to(ROOT)}: {rows} rows")


if __name__ == "__main__":
    main()
