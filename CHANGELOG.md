# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial repository structure with professional Python packaging
- Configuration management with pydantic-settings (YAML + local overrides)
- Raster inventory module with QA validation
- Nuth & Kääb (2011) coregistration with Deramp auto-tuning
- Coregistration evaluation: NMAD, bias, RMSE, spatial maps
- Google Drive sync script using rclone (pull/push/bisync)
- CLI tools: `llojeta-sync`, `llojeta-inventory`
- Comprehensive test suite with synthetic fixtures
- CI/CD: ruff, mypy, pytest, jupytext sync
- Jupytext paired notebooks (.ipynb + .py:percent)

## [0.1.0] - 2026-01-15

### Added
- First release: Coregistration pipeline (notebooks 00-02)
- Nuth & Kääb iterative 3D translation
- Deramp polynomial correction (order 1, 2) with factor optimization
- Quality gates: NMAD ≤ 1.0m, |bias| ≤ 0.1m on stable terrain
- Multi-epoch processing: 2018, 2020, 2023, 2025_A, 2025_B → master 2017
- Histogram and spatial residual map visualizations