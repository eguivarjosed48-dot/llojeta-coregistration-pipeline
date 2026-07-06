# Methodology

## Problem

UAV photogrammetric surveys of the same glacier flown years apart don't land
on the same geodetic reference by default — small horizontal/vertical shifts
and a systematic "tilt" (ramp) between DSMs accumulate from differences in
GCP configuration, camera calibration drift, and processing settings across
campaigns. Before any multitemporal comparison (mass balance, elevation
change) is meaningful, every historical DSM has to be co-registered onto a
single geodetic reference.

## Approach

1. **Reference selection.** One epoch is designated the *geodetic master*
   (`config/settings.yaml → files.geodetic_master`) — the DSM with the most
   reliable ground control, used purely as the alignment target.
2. **Stable terrain mask.** A hand-digitized polygon of bare, stable rock
   (outside the glacier extent, outside vegetation/snow) is rasterized onto
   the master grid. Elevation differences over this mask should be zero in a
   perfectly registered pair — any residual there is registration error, not
   real elevation change.
3. **Nuth & Kääb (2011) co-registration.** Iteratively estimates the
   horizontal shift (dx, dy) and vertical offset (dz) that minimize the
   aspect-dependent elevation residual over stable terrain.
4. **Deramp.** A polynomial surface is fit to any residual large-scale tilt
   remaining after Nuth & Kääb (common with older/less-controlled
   photogrammetric blocks) and subtracted.
5. **Auto-tuning.** Steps 3–4 are repeated for a small grid of deramp
   "amplification" factors and polynomial orders
   (`coregistration.auto_tune` in the config); whichever combination yields
   the lowest NMAD (Normalized Median Absolute Deviation) on stable terrain
   is kept.
6. **Orthophoto alignment.** The same horizontal shift found for the DSM is
   applied to that epoch's orthophoto, keeping DSM and Ortho spatially
   consistent.
7. **QC.** Notebook 02 recomputes stable-terrain statistics before/after and
   produces histograms and 2D residual maps so misalignment can be diagnosed
   visually, not just by a single summary number.

## Why NMAD, not RMSE

NMAD is robust to the outliers that show up constantly in UAV DSMs (blunders
at DSM edges, mismatched pixels near shadows/water) — a handful of bad pixels
won't dominate the metric the way they would with a plain RMSE.

## Known limitation

Co-registration quality is bounded by how well-distributed and how numerous
the stable-rock pixels are for a given epoch — flights with poor stable-rock
coverage (e.g. an incomplete survey) can't be fully corrected regardless of
tuning, and should be flagged rather than forced into the pipeline.
