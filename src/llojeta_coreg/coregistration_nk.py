import numpy as np
import xdem
import geoutils as gu
import warnings


def coregister_nk(dem_base, dem_target, mask_raster, iterations=2):
    """Pure Nuth & Kääb (2011) iterative co-registration. No deramp.

    Returns the horizontally/vertically shifted DEM plus the accumulated
    (dx, dy, dz) translation, independent of any later deramp step.
    """
    dem_temp = dem_target.copy()
    total_dx, total_dy, total_dz = 0.0, 0.0, 0.0

    for _ in range(iterations):
        nk = xdem.coreg.NuthKaab(subsample=1)
        nk.fit(dem_base, dem_temp, inlier_mask=mask_raster)
        dem_temp = nk.apply(dem_temp)

        shift = nk.meta.get("outputs", {}).get("affine", {})
        if "shift_x" in shift:
            total_dx += shift["shift_x"]
            total_dy += shift["shift_y"]
            total_dz += shift["shift_z"]

    stats = {"dx": total_dx, "dy": total_dy, "dz": total_dz}
    return dem_temp, stats


def amplify_deramp_parameters(deramp_model, factor_giro=1.0):
    if "outputs" not in deramp_model.meta:
        return deramp_model

    outputs = deramp_model.meta.get("outputs", {})
    fitorbin = outputs.get("fitorbin", None)

    if fitorbin is None:
        return deramp_model

    for key in ["fit_params", "coefficients", "params"]:
        if key in fitorbin:
            fitorbin[key] = np.array(fitorbin[key]) * factor_giro

    return deramp_model


def apply_deramp(dem_base, dem_target, mask_raster, poly_order=1, factor_giro=1.0):
    """Fit-and-apply a single polynomial deramp against dem_base over mask_raster."""
    dr = xdem.coreg.Deramp(poly_order=poly_order)
    dr.fit(dem_base, dem_target, inlier_mask=mask_raster)
    dr = amplify_deramp_parameters(dr, factor_giro=factor_giro)
    return dr.apply(dem_target)


def _mask_to_array(mask_raster):
    if isinstance(mask_raster, gu.Raster):
        return mask_raster.data.filled(False).squeeze()
    return np.array(mask_raster).squeeze()


def _nmad_over_mask(dem_base, dem_candidate, mask_array):
    """Reprojects dem_candidate onto dem_base's grid and computes NMAD of the
    elevation residual over the stable-terrain mask. Returns (nmad, dem_aligned)."""
    dem_aligned = dem_candidate.reproject(dem_base, resampling="bilinear")
    ddem_array = (dem_base - dem_aligned).data.squeeze()

    diffs = ddem_array[mask_array]
    diffs_clean = diffs[np.isfinite(diffs)]

    nmad = xdem.spatialstats.nmad(diffs_clean) if len(diffs_clean) > 0 else float("inf")
    return nmad, dem_aligned


def nmad_of_raw(dem_base, dem_target_raw, mask_raster):
    """NMAD of the untouched target DSM against the base, over mask_raster —
    the "do nothing" baseline that any coregistration result (NK alone, or
    NK+deramp) has to beat before it's adopted as the final product.

    Returns (nmad, dem_aligned) — dem_aligned is dem_target_raw reprojected
    onto dem_base's grid, with no shift applied, ready to be written out as
    the final product if it wins.
    """
    mask_array = _mask_to_array(mask_raster)
    return _nmad_over_mask(dem_base, dem_target_raw, mask_array)


def choose_final_product(nmad_raw, dem_raw_aligned, nmad_corrected, dem_corrected):
    """Coregistration is only adopted if it actually beats the raw, unshifted
    baseline on NMAD over stable terrain — the same "only keep it if it
    helps" rule already applied to deramp vs. NK-only, one level up. A weak
    or noisy stable-rock mask can make Nuth & Kääb chase noise instead of a
    real offset (observed on the Llojeta terrestrial 2016_A epoch: raw NMAD
    0.399m vs. 0.531m after NK+deramp), so this is not a hypothetical case.

    Returns (final_dem, coregistration_applied, final_nmad).
    """
    if nmad_corrected < nmad_raw:
        return dem_corrected, True, nmad_corrected
    return dem_raw_aligned, False, nmad_raw


def optimize_deramp(dem_base, dem_nk, mask_raster, search_factors, search_orders):
    """Auto-tunes deramp (factor x poly_order) on top of an already
    NK-corrected DEM.

    The "sin deramp" baseline — dem_nk exactly as it came out of
    coregister_nk, just reprojected onto dem_base's grid — is always
    evaluated as a competitor. If no factor/poly_order combination beats it
    on NMAD, deramp is skipped: best_factor/best_poly come back as None and
    the returned DEM is the NK-only result. Deramp is therefore genuinely
    optional per epoch, not a step forced onto every product.

    Returns: (best_dem, best_factor, best_poly, best_nmad, nmad_nk_baseline, tuning_log)
    """
    mask_array = _mask_to_array(mask_raster)

    nmad_baseline, dem_baseline_aligned = _nmad_over_mask(dem_base, dem_nk, mask_array)
    print(f"   🪨 NMAD solo-NK (baseline sin deramp): {nmad_baseline:.4f}m")

    tuning_log = [{"poly_order": None, "factor": None, "nmad": nmad_baseline}]
    best_dem = dem_baseline_aligned
    best_factor, best_poly, best_nmad = None, None, nmad_baseline

    print(f"   🔍 Auto-Tuning Deramp. Factores: {search_factors} | Grados: {search_orders}")
    for order in search_orders:
        print(f"     ► Evaluando Polinomio de Grado {order}...")
        for factor in search_factors:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                dem_deramped = apply_deramp(
                    dem_base, dem_nk, mask_raster, poly_order=order, factor_giro=factor
                )

            nmad, dem_aligned = _nmad_over_mask(dem_base, dem_deramped, mask_array)
            print(f"      • Factor {factor}: NMAD = {nmad:.4f}m")
            tuning_log.append({"poly_order": order, "factor": factor, "nmad": nmad})

            if nmad < best_nmad:
                best_nmad = nmad
                best_factor = factor
                best_poly = order
                best_dem = dem_aligned

    if best_factor is None:
        print(f"   🏆 Ganador: sin deramp (NMAD {best_nmad:.4f}m, ningún deramp lo mejoró)")
    else:
        print(f"   🏆 Ganador: Factor {best_factor} (Grado {best_poly}) | NMAD Final: {best_nmad:.4f}m")

    return best_dem, best_factor, best_poly, best_nmad, nmad_baseline, tuning_log
