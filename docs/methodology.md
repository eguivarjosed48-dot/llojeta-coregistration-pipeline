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
3. **Nuth & Kääb (2011) co-registration — run to convergence, on its own.**
   Iteratively estimates the horizontal shift (dx, dy) and vertical offset
   (dz) that minimize the aspect-dependent elevation residual over stable
   terrain (`coregistration.nk.iterations` in the config). This step is
   fully decoupled from deramp: `coregister_nk()` returns a DSM and a
   (dx, dy, dz) shift that never depend on whether deramp ends up being
   applied afterwards.
4. **Deramp — a separate, optional step.** A polynomial surface is fit to
   any residual large-scale tilt remaining after Nuth & Kääb (common with
   older/less-controlled photogrammetric blocks) and subtracted. Because an
   aggressively-amplified deramp can *introduce* error rather than remove
   it on some epochs, deramp is not assumed to help — it has to earn its
   place.
5. **Auto-tuning with a "no deramp" baseline.** `optimize_deramp()` grid-searches
   deramp amplification factors and polynomial orders
   (`coregistration.deramp.auto_tune` in the config) **and always includes
   the NK-only DEM as a competing baseline.** Whichever candidate — some
   deramp combination, or no deramp at all — yields the lowest NMAD
   (Normalized Median Absolute Deviation) on stable terrain is kept. If no
   deramp combination beats the NK-only baseline for a given epoch, deramp
   is skipped for that epoch and the final product is the NK-only DSM.
6. **Raw baseline — the correction has to beat doing nothing.** The whole
   point of steps 3-5 is to reduce NMAD on stable terrain, so that's also
   the test applied to their combined result: `choose_final_product()`
   compares the best NK(+deramp) NMAD against the NMAD of the *untouched*
   raw DSM (just reprojected onto the master grid, no shift). Whichever is
   lower is adopted as the final product; a tie favors the raw DSM. This
   is the same "only keep it if it helps" rule as step 5, one level up —
   and it isn't hypothetical: on the Llojeta terrestrial 2016_A epoch
   (vs. master 2017), NK+deramp reached NMAD=0.531m while the raw DSM was
   already at 0.399m over the same stable-rock mask. A weak/thin stable-rock
   mask overlap gives Nuth & Kääb's aspect-dependent fit little real signal
   to lock onto, so it can converge on noise instead of a genuine offset —
   worth checking explicitly rather than assuming any correction is
   automatically an improvement.
7. **Orthophoto alignment.** If (and only if) coregistration was adopted in
   step 6, the same horizontal shift found by Nuth & Kääb is applied to that
   epoch's orthophoto, keeping DSM and Ortho spatially consistent. When the
   raw DSM wins instead, the raw orthophoto is carried through unshifted.
   Deramp is a vertical surface correction and never touches the orthophoto
   either way.
8. **QC outputs.** Notebook 01 writes, per master epoch, a
   `coregistration_stats_<master_epoch>.csv` (one row per epoch: dx/dy/dz
   found by NK, NMAD after NK alone, whether deramp was applied and with
   which factor/poly_order, the raw-DSM NMAD, whether coregistration was
   ultimately adopted, and the final NMAD/% improvement vs. raw) plus a
   `QA_Coregistration_Report_<master_epoch>.md` rendered from that CSV for
   quick reading. Notebook 02 separately recomputes stable-terrain
   statistics before/after and produces histograms and 2D residual maps so
   misalignment can be diagnosed visually, not just by a single summary
   number — it's the notebook 02 check that first caught the 2016_A case
   above, since notebook 01's own CSV only compares NK-only vs. NK+deramp
   and never against doing nothing.

## Why NMAD, not RMSE

NMAD is robust to the outliers that show up constantly in UAV DSMs (blunders
at DSM edges, mismatched pixels near shadows/water) — a handful of bad pixels
won't dominate the metric the way they would with a plain RMSE.

## Known limitation

Co-registration quality is bounded by how well-distributed and how numerous
the stable-rock pixels are for a given epoch — flights with poor stable-rock
coverage (e.g. an incomplete survey) can't be fully corrected regardless of
tuning, and should be flagged rather than forced into the pipeline.
