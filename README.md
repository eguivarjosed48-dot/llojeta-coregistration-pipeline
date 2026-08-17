# Glaciar Llojeta — DEM Co-registration & QC Pipeline

[![tests](https://github.com/eguivarjosed48-dot/llojeta-coregistration-pipeline/actions/workflows/tests.yml/badge.svg)](https://github.com/eguivarjosed48-dot/llojeta-coregistration-pipeline/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

Automated Python pipeline for co-registering multitemporal UAV-derived Digital
Surface Models (DSMs) of Glaciar Llojeta (La Paz, Bolivia) using **Nuth & Kääb (2011)**
translation correction coupled with an auto-tuned **deramping** step, followed by
a quantitative QC/evaluation stage.

This repo is a **scoped cut** of a larger multitemporal glaciological study
(mass balance, hypsometry, hydrology, surface kinematics). Those downstream
stages belong to a separate research phase and are intentionally excluded here —
this repo covers only **co-registration and its QC**, end to end, as a
self-contained, reproducible unit.

## What it does

| Notebook | Purpose |
|---|---|
| [`00_bootstrap.ipynb`](notebooks/00_bootstrap.ipynb) | Resolve environment/config, build a raster inventory, verify every epoch has a complete DSM+Ortho pair. |
| [`01_coregistration_nuth_kaab.ipynb`](notebooks/01_coregistration_nuth_kaab.ipynb) | For each historical DSM, runs Nuth & Kääb to convergence against a geodetic-master epoch over a stable-rock mask, then evaluates deramp as a separate, optional step (auto-tuned factor/polynomial order, kept only if it beats the NK-only NMAD). Applies the NK horizontal shift to the matching orthophoto. Emits `coregistration_stats_<epoch>.csv` and a QC markdown report rendered from it. |
| [`02_coregistration_evaluation.ipynb`](notebooks/02_coregistration_evaluation.ipynb) | Quantifies the improvement: NMAD/median before vs. after, comparative histograms, and 2D spatial residual maps over the stable-rock mask. |

**Method in one line:** for each slave DSM, fit-and-apply Nuth & Kääb
(horizontal/vertical shift) to convergence over stable terrain; then, as a
separate step, search a small grid of deramp factors/polynomial orders and
compare each against a "no deramp" baseline, keeping whichever candidate
minimizes NMAD — deramp is only applied if it actually helps; finally
propagate the NK horizontal shift to the paired orthophoto.

## Project structure

```
.
├── config/settings.yaml        # single source of truth for paths & parameters
├── notebooks/                  # 00 → 02, run in order
├── src/llojeta_coreg/          # importable package (pip install -e .)
│   ├── paths.py                # environment/config resolution
│   ├── raster_inventory.py     # inventory, name parsing, DSM/Ortho pair QA
│   └── coregistration_nk.py    # Nuth & Kääb + Deramp core + auto-tuning
├── tests/                      # unit tests for the pure logic (pytest)
├── data/                       # not tracked in git — see data/README.md
├── docs/methodology.md         # longer write-up of the co-registration method
├── environment.yml             # conda-forge env (recommended)
├── requirements.txt            # pip fallback
└── pyproject.toml              # editable package install
```

## Setup

Geospatial dependencies (`rasterio`, `geopandas`) are much less painful via
conda-forge than pip, so that's the recommended path:

```bash
conda env create -f environment.yml
conda activate llojeta-coreg
```

Pip alternative:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

Then point the pipeline at your data (see [`data/README.md`](data/README.md)
and `.env.example`) and run the notebooks in order, 00 → 01 → 02.

## Data

Raw UAV imagery/DSMs are not included in this repo (large binary files, and
in this case proprietary survey data). The pipeline expects a `01_raw/`,
`02_processed/`, `03_outputs/` layout — see [`data/README.md`](data/README.md)
for the exact expected filenames and folder contents, and `.env.example` for
pointing the pipeline at wherever that data actually lives on your machine.

## Notes on reproducibility

- `config/settings.yaml` is the single configuration file; there's no
  `settings_v2.yaml`/`settings_v3.yaml` fork-per-experiment — parameter changes
  go through git history instead.
- `src/llojeta_coreg` is pip-installable (`pyproject.toml`), so notebooks
  import it the same way regardless of where they're launched from — no
  `sys.path.append` hacks.
- `src/llojeta_coreg/paths.py` resolves the data location for three
  environments (local, your own server via `LLOJETA_DATA_ROOT`, or Google
  Colab) so the same notebooks run unmodified in any of them.
- Notebook outputs are stripped before commit (see `.pre-commit-config.yaml`)
  to keep the git history free of embedded plot binaries.

## License

MIT — see [`LICENSE`](LICENSE). If you use this methodology or code in
academic work, please cite as described in [`CITATION.cff`](CITATION.cff).
