# Analisis kekeringan dan musim hujan dengan GRASS dan Python

Seri tutorial dari [OSGeo Indonesia](https://osgeo.id/). English: [README.md](README.md).

**Baca di [osgeo.id/pygrass-climate-analysis](https://osgeo.id/pygrass-climate-analysis/)**, dalam bahasa Indonesia atau bahasa Inggris.

![Lanskap sabana di Nusa Tenggara Timur, kering di kiri dan hijau di bawah awan hujan di kanan, dengan sel raster di atas daratan dan batang curah hujan di bagian bawah](assets/figures/dry-to-wet.svg)

Analisis kekeringan dan musim hujan dengan [GRASS](https://grass.osgeo.org/) 8.5 yang dikendalikan dari Python, sebagian besar melalui
pustaka pygrass, pada 47 tahun data cuaca harian
[AgERA5](https://cds.climate.copernicus.eu/datasets/sis-agrometeorological-indicators?tab=overview) untuk Nusa Tenggara
Timur (NTT): evapotranspirasi acuan, Evaporative Demand Drought Index (EDDI), EDDI per kabupaten/kota dan untuk setiap
El Nino dalam periode 1979-2025, serta awal musim hujan. Hasilnya diperiksa di setiap langkah, dan setiap bab diakhiri
dengan checkpoint.

| | Chapter | Bab |
|---|---|---|
| 1 | [Setup and data planning](en/01-setup-and-data-planning.ipynb) | [Persiapan dan perencanaan data](id/01-setup-and-data-planning.ipynb) |
| 2 | [GRASS for climate data](en/02-grass-for-climate.ipynb) | [GRASS untuk data iklim](id/02-grass-for-climate.ipynb) |
| 3 | [Importing the record and checking it](en/03-import-and-qc.ipynb) | [Mengimpor rekaman data dan memeriksanya](id/03-import-and-qc.ipynb) |
| 4 | [Reference evapotranspiration in GRASS](en/04-reference-et.ipynb) | [Evapotranspirasi acuan di GRASS](id/04-reference-et.ipynb) |
| 5 | [The Evaporative Demand Drought Index](en/05-eddi.ipynb) | [Evaporative Demand Drought Index](id/05-eddi.ipynb) |
| 6 | [Analysis and communication](en/06-analysis-and-communication.ipynb) | [Analisis dan komunikasi](id/06-analysis-and-communication.ipynb) |
| 7 | [When the rains start](en/07-rainy-season-onset.ipynb) | [Kapan hujan dimulai](id/07-rainy-season-onset.ipynb) |

## Untuk siapa

Pembaca yang terbiasa dengan Python dan data iklim atau SIG, tetapi baru mengenal GRASS. Setiap bab dibangun di atas
bab-bab sebelumnya.

## Cakupan dan batasan tutorial ini

Tutorial tentang analisis iklim di GRASS dari Python, dan tentang memeriksa setiap hasilnya. Ini bukan sistem
pemantauan kekeringan atau prakiraan musim, dan petanya bukan saran untuk bertanam atau mengelola air.

- Datanya berasal dari AgERA5, grid 0.1 derajat yang diturunkan dari reanalisis ERA5, bukan dari penakar hujan.
- Tanggal awal musim hujan menerapkan aturan BMKG pada setiap sel grid, bukan pada Zona Musim BMKG: tanggal itu bukan
  tanggal BMKG.
- EDDI mengukur kebutuhan evaporatif, bukan kekeringan di lapangan; periode acuan dan kategorinya adalah pilihan yang
  dijelaskan di bab-bab tutorial.
- Hasilnya berlaku untuk NTT dari 1979 sampai 2025. Metodenya dapat dibawa ke tempat lain; angkanya tidak.
- Tutorial ini memakai bagian GRASS yang diperlukan analisis ini, terutama raster dan temporal framework, bukan
  seluruh GRASS.

Halaman depan situs menjelaskan lebih lanjut: [bahasa Indonesia](https://osgeo.id/pygrass-climate-analysis/id/),
[English](https://osgeo.id/pygrass-climate-analysis/en/).

## Menjalankan bab-bab

1. Buat environment: `conda env create -f environment.yml` (GRASS 8.5 dari conda-forge). Bab 1, bagian 2, menjelaskan
   instalasi di Windows, tempat seri ini ditulis dan diuji, serta di Linux dan macOS.
2. Sunting bagian `paths` di [`config.yml`](config.yml). Unduhan, GRASS database, dan keluaran harus disimpan di folder
   lokal di luar folder yang disinkronkan ke cloud; atur `agera5_archive` ke `null` kecuali Anda memiliki arsip AgERA5
   lokal.
3. Untuk mengunduh dari Copernicus Climate Data Store, Anda memerlukan akun gratis dan berkas `.cdsapirc` (Bab 1,
   bagian 5).
4. Buka notebook di `id/` atau `en/` dengan kernel `climate`, lalu jalankan secara berurutan. Notebook tersebut
   mengimpor paket bantu kecil di `src/pgca/` (memulai GRASS, menyiapkan AgERA5, ET0, EDDI, awal musim hujan,
   pratinjau); setiap bab menemukannya sendiri.

Notebook disimpan bersama keluaran dari eksekusi penulis; menjalankannya akan mengganti keluaran itu dengan keluaran
Anda.

## Asal angka-angka

Setiap angka dalam bab berasal dari keluaran sel di bab yang sama atau dari satu baris di halaman sumber
([bahasa Indonesia](id/sources.qmd), [English](en/sources.qmd)), yang menyebutkan bagaimana angka itu diukur atau dari
mana dibaca.

## Susunan repositori

| Path | Isinya |
|---|---|
| `en/`, `id/` | bab-bab berupa notebook yang sudah dieksekusi, halaman depan, dan halaman sumber, dalam bahasa Inggris dan bahasa Indonesia |
| `src/pgca/` | paket bantu yang diimpor oleh bab-bab |
| `config.yml`, `environment.yml` | pengaturan yang dibaca setiap bab, dan environment conda |
| `_quarto.yml`, `index.qmd`, `assets/` | situs web, dengan struktur dan gaya [osgeo.id](https://osgeo.id/) |
| `.github/` | workflow yang membangun dan menerbitkan situs web |

Situs web dibangun oleh GitHub Actions hanya dengan [Quarto](https://quarto.org/): notebook sudah menyimpan
keluarannya, sehingga penerbitan tidak memerlukan GRASS maupun data.

## Pengelola dan lisensi

Dikelola oleh Benny Istanto untuk OSGeo Indonesia. Pertanyaan dan koreksi:
[issues](https://github.com/osgeoid/pygrass-climate-analysis/issues).

Kode dan teks berlisensi [Mozilla Public License 2.0](LICENSE). Data mengikuti ketentuannya masing-masing: AgERA5
berasal dari Copernicus Climate Change Service dengan lisensi CC-BY (Bab 1, bagian 4); lapisan kabupaten/kota dan
provinsi dari geoBoundaries berlisensi CC BY 3.0 IGO dan ODbL 1.0 (Bab 6).
