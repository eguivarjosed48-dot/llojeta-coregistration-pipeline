# Data

Raw and processed rasters are **not tracked in git** (see `.gitignore`) —
UAV-derived DSMs/orthophotos are large GeoTIFFs and, in this project, come
from proprietary survey campaigns.

## Expected layout

The pipeline expects three folders, wherever `LLOJETA_DATA_ROOT` (or the
relative paths in `config/settings.yaml`) point to:

```
01_raw/llojeta/
├── 2017_DSM.tif
├── 2017_Ortho.tif
├── 2018_DSM.tif
├── 2018_Ortho.tif
├── ...
└── 2025_B_DSM.tif   # naming: {epoch}_{DSM|Ortho}.tif, epoch = YYYY or YYYY_X

02_processed/
└── mascaras/
    └── poligono_roca_estable/
        └── poligono_roca_estable.shp   # stable-rock control polygon (+ .shx/.dbf/.prj)

03_outputs/
├── 01_coregistration/       # written by notebook 01
└── 02_coregistration_eval/  # written by notebook 02
```

Filenames are parsed by `llojeta_coreg.raster_inventory.parse_raster_name`,
which expects exactly `{epoch}_{DSM|Ortho}.tif` (case-insensitive), where
`epoch` is a 4-digit year optionally suffixed with `_<letter>` for multiple
campaigns in the same year (e.g. `2025_B`).

## Sample data

`data/sample/` is kept out of `.gitignore` (see the `!data/sample/**` rule)
in case you want to commit a small, cropped, non-proprietary DSM/mask pair
here later so the notebooks can run end-to-end for a reviewer without access
to the full dataset. Empty for now.
