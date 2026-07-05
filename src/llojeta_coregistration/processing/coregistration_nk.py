"""
Nuth & Kääb (2011) co-registration with Deramp optimization.

Implements iterative coregistration with automatic parameter tuning
to minimize NMAD on stable terrain.
"""
import warnings
import numpy as np
import xdem
import geoutils as gu
from typing import Optional
from dataclasses import dataclass


@dataclass
class CoregistrationResult:
    """Container for coregistration results."""
    dem_coregistered: "xdem.DEM"
    total_dx: float
    total_dy: float
    total_dz: float
    deramp_factor: float
    deramp_poly_order: int
    nmad_final: float
    tuning_log: list[dict]


def amplify_deramp_parameters(deramp_model: "xdem.coreg.Deramp", factor_giro: float = 1.0) -> "xdem.coreg.Deramp":
    """
    Amplify Deramp polynomial coefficients by a factor.

    Args:
        deramp_model: Fitted Deramp model from xdem
        factor_giro: Amplification factor (0.0 = no deramp, 1.0 = standard)

    Returns:
        Modified Deramp model with scaled coefficients
    """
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


def coregister_dem_nk_deramp(
    dem_base: "xdem.DEM",
    dem_target: "xdem.DEM",
    mask_raster: "gu.Raster | np.ndarray",
    factor_giro: float = 1.0,
    poly_order: int = 1,
    iterations: int = 2,
) -> tuple["xdem.DEM", dict]:
    """
    Coregister target DEM to base DEM using Nuth & Kääb + Deramp.

    Args:
        dem_base: Reference DEM (master)
        dem_target: DEM to coregister
        mask_raster: Boolean mask of stable terrain (geoutils.Raster or numpy array)
        factor_giro: Deramp amplification factor
        poly_order: Polynomial order for Deramp (1 or 2)
        iterations: Number of Nuth-Kaab + Deramp cycles

    Returns:
        Tuple of (coregistered DEM, stats dict with total dx, dy, dz)
    """
    dem_temp = dem_target.copy()
    total_dx, total_dy, total_dz = 0.0, 0.0, 0.0

    for i in range(iterations):
        # Nuth & Kääb translation
        nk = xdem.coreg.NuthKaab(subsample=1)
        nk.fit(dem_base, dem_temp, inlier_mask=mask_raster)
        dem_temp = nk.apply(dem_temp)

        if "shift_x" in nk.meta.get("outputs", {}):
            total_dx += nk.meta["outputs"]["shift_x"]
            total_dy += nk.meta["outputs"]["shift_y"]
            total_dz += nk.meta["outputs"]["shift_z"]

        # Deramp (tilt correction)
        dr = xdem.coreg.Deramp(poly_order=poly_order)
        dr.fit(dem_base, dem_temp, inlier_mask=mask_raster)
        dr = amplify_deramp_parameters(dr, factor_giro=factor_giro)
        dem_temp = dr.apply(dem_temp)

    # Final Nuth & Kääb pass
    nk_final = xdem.coreg.NuthKaab(subsample=1)
    nk_final.fit(dem_base, dem_temp, inlier_mask=mask_raster)
    dem_final = nk_final.apply(dem_temp)

    if "shift_x" in nk_final.meta.get("outputs", {}):
        total_dx += nk_final.meta["outputs"]["shift_x"]
        total_dy += nk_final.meta["outputs"]["shift_y"]
        total_dz += nk_final.meta["outputs"]["shift_z"]

    stats = {
        "total_dx": total_dx,
        "total_dy": total_dy,
        "total_dz": total_dz,
    }
    return dem_final, stats


def optimize_deramp_factor(
    dem_base: "xdem.DEM",
    dem_target: "xdem.DEM",
    mask_raster: "gu.Raster | np.ndarray",
    search_factors: Optional[list[float]] = None,
    search_orders: Optional[list[int]] = None,
    iterations: int = 2,
    verbose: bool = True,
) -> tuple["xdem.DEM", dict, float, int, float, list[dict]]:
    """
    Auto-tune Deramp factor and polynomial order to minimize NMAD.

    Args:
        dem_base: Reference DEM (master)
        dem_target: DEM to coregister
        mask_raster: Stable terrain mask
        search_factors: List of factors to test (default from config)
        search_orders: List of polynomial orders to test (default [1, 2])
        iterations: Number of NK+Deramp cycles per test
        verbose: Print progress

    Returns:
        Tuple of (best_dem, best_stats, best_factor, best_order, best_nmad, tuning_log)
    """
    from llojetta_coregistration.config import settings

    if search_factors is None:
        search_factors = settings.coregistration.auto_tune.factors
    if search_orders is None:
        search_orders = settings.coregistration.auto_tune.poly_orders

    best_factor, best_order = None, None
    best_nmad = float('inf')
    best_dem, best_stats = None, None
    tuning_log = []

    if verbose:
        print(f"   🔍 Auto-tuning: factors={search_factors} | orders={search_orders}")

    # Prepare mask array for NMAD calculation
    if isinstance(mask_raster, gu.Raster):
        mask_array = mask_raster.data.filled(False).squeeze()
    else:
        mask_array = np.array(mask_raster).squeeze()

    for order in search_orders:
        if verbose:
            print(f"     ► Evaluating polynomial order {order}...")

        for factor in search_factors:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                dem_temp, stats_temp = coregister_dem_nk_deramp(
                    dem_base, dem_target, mask_raster,
                    factor_giro=factor, poly_order=order, iterations=iterations
                )

            # Align to master grid for comparison
            dem_temp_aligned = dem_temp.reproject(dem_base, resampling='bilinear')
            ddem = dem_base - dem_temp_aligned
            ddem_array = ddem.data.squeeze()

            # Extract stable terrain differences
            rock_diffs = ddem_array[mask_array]
            diffs_clean = rock_diffs[np.isfinite(rock_diffs)]

            current_nmad = xdem.spatialstats.nmad(diffs_clean) if len(diffs_clean) > 0 else float('inf')

            if verbose:
                print(f"      • Factor {factor}: NMAD = {current_nmad:.4f}m")

            tuning_log.append({
                'poly_order': order,
                'factor': factor,
                'nmad': float(current_nmad),
            })

            if current_nmad < best_nmad:
                best_nmad = current_nmad
                best_factor = factor
                best_order = order
                best_dem = dem_temp_aligned
                best_stats = stats_temp

    if verbose:
        print(f"   f"   🏆 Winner: factor={best_factor} (order={best_order}) | NMAD={best_nmad:.4f}m")

    return best_dem, best_stats, best_factor, best_order, best_nmad, tuning_log


def extract_translation_vector(stats: dict) -> tuple[float, float, float]:
    """
    Extract translation vector from coregistration stats.

    Args:
        stats: Stats dict from coregister_dem_nk_deramp or optimize_deramp_factor

    Returns:
        Tuple of (dx, dy, dz) in meters
    """
    return stats["total_dx"], stats["total_dy"], stats["total_dz"]


def apply_translation_to_ortho(
    ortho_path: Path | str,
    dx: float,
    dy: float,
    output_path: Path | str,
) -> None:
    """
    Apply translation to orthophoto using affine transform.

    Args:
        ortho_path: Path to input orthophoto
        dx: X translation (meters)
        dy: Y translation (meters)
        output_path: Path to save corrected orthophoto
    """
    import affine
    import geoutils as gu

    ortho_raw = gu.Raster(ortho_path)
    new_transform = affine.Affine.translation(dx, dy) * ortho_raw.transform
    ortho_corrected = gu.Raster.from_array(
        data=ortho_raw.data,
        transform=new_transform,
        crs=ortho_raw.crs,
        nodata=ortho_raw.nodata
    )
    ortho_corrected.to_file(output_path)