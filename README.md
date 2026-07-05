# Llojetta Coregistration Pipeline

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![CI](https://github.com/eguivarjosed48-dot/llojeta-coregistration-pipeline/workflows/CI/badge.svg)](https://github.com/eguivarjosed48-dot/llojeta-coregistration-pipeline/actions/workflows/ci.yml)
[![Code style: ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

> **DEM co-registration for Glaciar Llojeta (Cordillera Real, Bolivia) using Nuth & Kääb (2011) with Deramp optimization and quality assessment.**

## Overview

This repository contains the **coregistration and QC stage** (notebooks 00-02) of a multi-temporal geodetic mass balance study for Glaciar Llojeta. The pipeline aligns historical UAV-derived DSMs (2017–2025) to a 2017 master reference using the iterative Nuth & Kääb algorithm with automatic Deramp (tilt) parameter optimization.

**Key Features:**
- **Nuth & Kääb (2011)** iterative 3D translation correction
- **Deramp optimization** — auto-tunes polynomial order (1, 2) and amplification factor to minimize NMAD on stable terrain
- **Quality gates** — NMAD ≤ 1.0 m, |median bias| ≤ 0.1 m on stable rock
- **Reproducible** — configuration via YAML, environment-agnostic paths, locked dependencies
- **Portable** — runs on MacBook (M1), Windows, Linux (Debian server) with Google Drive sync

## Pipeline Stages

| Notebook | Description | Output |
|----------|-------------|--------|
| `00_bootstrap.ipynb` | Environment validation, raster inventory, QA | Verified data inventory |
| `01_nuth_kaab_coregistration.ipynb` | Coregistration with auto-tuning | Coregistered DSMs + orthos |
| `02_coregistration_evaluation.ipynb` | QC: NMAD, bias, RMSE, spatial maps | Evaluation report + plots |

## Quick Start

### Prerequisites

| Tool | Install |
|------|---------|
| **uv** (package manager) | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| **rclone** (Google Drive sync) | `brew install rclone` / `sudo apt install rclone` |
| **GDAL** (system) | `brew install gdal` / `sudo apt install libgdal-dev gdal-bin` |
| **Python 3.12** | `uv python install 3.12` |

### Installation

```bash
# Clone repository
git clone https://github.com/eguivarjosed48-dot/llojeta-coregistration-pipeline.git
cd llojeta-coregistration-pipeline

# Install dependencies (creates .venv automatically)
uv sync --all-extras --dev

# Configure rclone for Google Drive (one-time per machine)
rclone config
# → New remote → name: gdrive → type: drive → scope: drive
```

### Configuration

```bash
# Copy example and edit paths for your environment
cp config/settings.local.yaml.example config/settings.local.yaml
# Edit config/settings.local.yaml with your Google Drive / local paths
```

**Example `settings.local.yaml` (MacBook with Google Drive File Stream):**
```yaml
paths:
  raw_rasters_rel: "/Users/eguivar/Library/CloudStorage/GoogleDrive-.../data/raw"
  processed_data_rel: "/Users/eguivar/Library/CloudStorage/GoogleDrive-.../data/processed"
  outputs_rel: "/Users/eguivar/Library/CloudStorage/GoogleDrive-.../outputs"
  stable_rock_mask_rel: "/Users/eguivar/Library/CloudStorage/GoogleDrive-.../data/masks/stable_rock.shp"
```

### Data Sync (Google Drive)

```bash
# Pull raw data FROM Google Drive
uv run llojetta-sync pull raw

# Push processed results TO Google Drive
uv run llojetta-sync push processed

# Bidirectional sync
uv run llojetta-sync bisync all

# Check status
uv run llojetta-sync status all
```

### Run Pipeline

```bash
# Option 1: Jupyter (recommended for development)
uv run jupyter notebook
# Execute notebooks in order: 00 → 01 → 02

# Option 2: CLI inventory check
uv run llojetta-inventory scan
```

## Repository Structure

```
llojeta-coregistration-pipeline/
├── .github/workflows/          # CI/CD (lint, type-check, test)
├── config/
│   ├── settings.yaml           # Template (committed)
│   └── settings.local.yaml     # Local paths (gitignored)
├── data/                       # Gitignored - data directories
│   ├── raw/                    # Original DSMs/Orthos
│   ├── processed/              # Coregistered outputs
│   └── masks/                  # Stable rock / glacier masks
├── notebooks/
│   └── coregistration/         # 00, 01, 02 (synced .ipynb + .py)
├── src/llojeta_coregistration/ # Installable package
│   ├── config.py               # Pydantic settings management
│   ├── io/                     # Raster inventory, paths, masks
│   ├── processing/             # Nuth & Kääb + Deramp optimization
│   └── viz/                    # QC plots (histograms, spatial maps)
├── tests/                      # Pytest suite with synthetic fixtures
├── scripts/
│   ├── sync_gdrive.py          # rclone wrapper (llojeta-sync)
│   └── inventory_cli.py        # Inventory CLI (llojeta-inventory)
├── pyproject.toml              # Package config, deps, tool config
├── uv.lock                     # Locked dependencies
└── README.md
```

## Configuration Details

### `config/settings.yaml` (committed)
- Project metadata (name, CRS, location)
- Relative paths (resolved from repo root)
- Coregistration parameters (auto-tune search space, quality thresholds)

### `config/settings.local.yaml` (gitignored)
- **Override absolute paths** for your environment
- Machine-specific: MacBook, Windows, Debian server
- Never committed — each machine has its own

## Quality Assessment

The pipeline evaluates coregistration quality on **stable terrain** using:

| Metric | Threshold | Description |
|--------|-----------|-------------|
| **NMAD** | ≤ 1.0 m | Normalized Median Absolute Deviation |
| **Median Bias** | ≤ 0.1 m | Systematic vertical offset |
| **RMSE** | — | Root Mean Square Error (reported) |

Outputs:
- `outputs/02_evaluation/coregistration_evaluation_2017.csv` — statistics table
- `outputs/02_evaluation/histograms/` — before/after histogram comparisons
- `outputs/02_evaluation/spatial_qa_maps/` — spatial residual maps (RdBu, centered at 0)
- `outputs/02_evaluation/Evaluation_Report_2017.md` — markdown report

## Development

```bash
# Run tests
uv run pytest -v

# Lint & format
uv run ruff check src tests
uv run ruff format src tests

# Type check
uv run mypy src

# Pre-commit hooks (optional)
uv run pre-commit install
```

## Citation

If you use this pipeline in your research, please cite:

```bibtex
@software{eguivar2026llojeta,
  author       = {Eguivar, José M.},
  title        = {Llojetta Coregistration Pipeline: Nuth & Kääb DEM alignment with Deramp optimization},
  year         = {2026},
  publisher    = {GitHub},
  url          = {https://github.com/eguivarjosed48-dot/llojeta-coregistration-pipeline},
  note         = {Glaciar Llojeta, Cordillera Real, Bolivia}
}
```

**Methodological reference:**
> Nuth, C. & Kääb, A. (2011). Co-registration and bias corrections of satellite elevation data sets for quantifying glacier thickness change. *The Cryosphere*, 5(1), 271–290. https://doi.org/10.5194/tc-5-271-2011

## License

MIT License — see [LICENSE](LICENSE) for details.

---

**Universidad Mayor de San Andrés (UMSA) · La Paz, Bolivia · 2026**  
Supervised by PhD. Edson Ramírez (UMSA) and Univ.-Prof. Dr. Ekkehard Jordan a.D. (HHU Düsseldorf)