# Drought and rainy-season analysis with GRASS and Python

<!-- working-repo -->
> This is the working repository. The published version is rendered at <https://osgeo.id/pygrass-climate-analysis/en/>
> from the source at <https://github.com/osgeoid/pygrass-climate-analysis>, where issues and pull requests go.
<!-- /working-repo -->

A tutorial series by [OSGeo Indonesia](https://osgeo.id/). Bahasa Indonesia: [tools/public/README.id.md](tools/public/README.id.md) (the public repository's README.id.md).

**Read it at [osgeo.id/pygrass-climate-analysis](https://osgeo.id/pygrass-climate-analysis/)**, in English or Bahasa Indonesia.

![A savanna landscape in Nusa Tenggara Timur, dry on the left and green under rain clouds on the right, with raster cells over the land and rain bars along the foot](assets/figures/dry-to-wet.svg)

Drought and rainy-season analysis with [GRASS](https://grass.osgeo.org/) 8.5 driven from Python, mostly through its pygrass library, on
47 years of daily [AgERA5](https://cds.climate.copernicus.eu/datasets/sis-agrometeorological-indicators?tab=overview)
weather for Nusa Tenggara Timur (NTT), Indonesia: reference evapotranspiration, the Evaporative Demand Drought Index
(EDDI), EDDI by district and across every El Nino of 1979-2025, and the start of the rainy season. Results are checked
as they are made, and every chapter ends with a checkpoint.

| | Chapter | Bab |
|---|---|---|
| 1 | [Setup and data planning](en/01-setup-and-data-planning.ipynb) | [Persiapan dan perencanaan data](id/01-setup-and-data-planning.ipynb) |
| 2 | [GRASS for climate data](en/02-grass-for-climate.ipynb) | [GRASS untuk data iklim](id/02-grass-for-climate.ipynb) |
| 3 | [Importing the record and checking it](en/03-import-and-qc.ipynb) | [Mengimpor rekaman data dan memeriksanya](id/03-import-and-qc.ipynb) |
| 4 | [Reference evapotranspiration in GRASS](en/04-reference-et.ipynb) | [Evapotranspirasi acuan di GRASS](id/04-reference-et.ipynb) |
| 5 | [The Evaporative Demand Drought Index](en/05-eddi.ipynb) | [Evaporative Demand Drought Index](id/05-eddi.ipynb) |
| 6 | [Analysis and communication](en/06-analysis-and-communication.ipynb) | [Analisis dan komunikasi](id/06-analysis-and-communication.ipynb) |
| 7 | [When the rains start](en/07-rainy-season-onset.ipynb) | [Kapan hujan dimulai](id/07-rainy-season-onset.ipynb) |

## Who it is for

Readers at home with Python and with climate or GIS data, but new to GRASS. Each chapter builds on the ones before it.

## What this tutorial is, and is not

A tutorial about doing climate analysis in GRASS from Python, and about checking each result. It is not a drought
monitor or a season forecast, and its maps are not advice for planting or for managing water.

- The data come from AgERA5, a 0.1 degree grid derived from the ERA5 reanalysis, not from rain gauges.
- The rainy-season dates apply BMKG's rule to each grid cell, not to BMKG's season zones: they are not BMKG's dates.
- EDDI measures evaporative demand, not drought on the ground; its baseline and categories are choices the chapters
  explain.
- The results are about NTT from 1979 to 2025. The methods carry over; the numbers do not.
- It uses the parts of GRASS this analysis needs, mostly rasters and the temporal framework, not all of GRASS.

The home page of the site says more: [English](https://osgeo.id/pygrass-climate-analysis/en/),
[Bahasa Indonesia](https://osgeo.id/pygrass-climate-analysis/id/).

## Running the chapters

1. Create the environment: `conda env create -f environment.yml` (GRASS 8.5 from conda-forge). Chapter 1, section 2,
   covers Windows, where the series was written and tested, and Linux and macOS.
2. Edit the `paths` section of [`config.yml`](config.yml). Downloads, the GRASS database and outputs must go to local
   folders outside any cloud-synced folder; set `agera5_archive` to `null` unless you have a local AgERA5 archive.
3. For downloads from the Copernicus Climate Data Store you need a free account and a `.cdsapirc` file (Chapter 1,
   section 5).
4. Open the notebooks in `en/` or `id/` with the `climate` kernel and run them in order. They import the small helper
   package in `src/pgca/` (starting GRASS, staging AgERA5, ET0, EDDI, rainy-season onset, previews); each chapter
   finds it by itself.

The notebooks are stored with the outputs of the author's run; running them replaces those outputs with yours.

## Where the numbers come from

Every number in the chapters comes from a cell output in the same chapter or from a row of the sources page
([English](en/sources.qmd), [Bahasa Indonesia](id/sources.qmd)), which says how it was measured or where it was read.

## Repository layout

| Path | What it holds |
|---|---|
| `en/`, `id/` | the chapters as executed notebooks, the landing pages and the sources pages, in English and Bahasa Indonesia |
| `src/pgca/` | small Python helpers the chapters import (session start, AgERA5 staging, ET0, EDDI, onset, previews) |
| `tests/` | `pytest` tests for `src/pgca` |
| `i18n/` | the translation: `i18n/id/ch0N.yml` holds the Indonesian text of every cell, `i18n/en/ch0N.yml` the English it translates |
| `tools/` | how the chapters are made: `build_ch0N.py` generates a chapter, `run_chapter.sh` runs and freezes it into `en/`, `build_id.py` builds its Indonesian copy, `check_id.py` and `check_site.py` check them, `draw_hero.py` draws the home-page illustration |
| `_quarto.yml`, `index.qmd`, `assets/` | the website, in the structure and style of [osgeo.id](https://osgeo.id/) |

This is the maintainer's private working repository. The public repository, osgeoid/pygrass-climate-analysis, holds
only what readers and the website need; `python tools/export_public.py` assembles it in
`../pygrass-climate-analysis-osgeoid/`, the clone of the public repository (public README, .gitignore and workflow from `tools/public/`). Its workflow builds
the website with Quarto alone. To check the site locally: `bash tools/render_local.sh`.

## Maintainer and licence

Maintained by Benny Istanto for OSGeo Indonesia. Questions and corrections:
[issues](https://github.com/osgeoid/pygrass-climate-analysis/issues).

Code and text under the [Mozilla Public License 2.0](LICENSE). The data keep their own terms: AgERA5 is from the
Copernicus Climate Change Service under the CC-BY licence (Chapter 1, section 4); the geoBoundaries district and
province layers are under CC BY 3.0 IGO and ODbL 1.0 (Chapter 6).
