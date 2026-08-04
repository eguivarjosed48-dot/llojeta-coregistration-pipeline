import numpy as np
import xdem
import geoutils as gu
import warnings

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

def coregister_dem_nk_deramp(dem_base, dem_target, mask_raster, factor_giro=1.0, poly_order=1, iterations=2):
    dem_temp = dem_target.copy()
    total_dx, total_dy, total_dz = 0.0, 0.0, 0.0

    for i in range(iterations):
        nk = xdem.coreg.NuthKaab(subsample=1)
        nk.fit(dem_base, dem_temp, inlier_mask=mask_raster)
        dem_temp = nk.apply(dem_temp)
        
        affine_out = nk.meta.get("outputs", {}).get("affine", {})
        if "shift_x" in affine_out:
             total_dx += affine_out["shift_x"]
             total_dy += affine_out["shift_y"]
             total_dz += affine_out["shift_z"]

        dr = xdem.coreg.Deramp(poly_order=poly_order)
        dr.fit(dem_base, dem_temp, inlier_mask=mask_raster)
        dr = amplify_deramp_parameters(dr, factor_giro=factor_giro)
        dem_temp = dr.apply(dem_temp)

    nk_final = xdem.coreg.NuthKaab(subsample=1)
    nk_final.fit(dem_base, dem_temp, inlier_mask=mask_raster)
    dem_final = nk_final.apply(dem_temp)
    
    if "shift_x" in nk_final.meta.get("outputs", {}):
        total_dx += nk_final.meta["outputs"]["shift_x"]
        total_dy += nk_final.meta["outputs"]["shift_y"]
        total_dz += nk_final.meta["outputs"]["shift_z"]

    stats_final = {'total_dx': total_dx, 'total_dy': total_dy, 'total_dz': total_dz}
    return dem_final, stats_final

def optimize_deramp_factor(dem_base, dem_target, mask_raster, search_factors=[0.0, 1.0], search_orders=[1], iterations=2):
    best_factor, best_poly = None, None
    best_nmad = float('inf')
    best_dem, best_stats = None, None
    tuning_log = []

    print(f"   🔍 Iniciando Auto-Tuning Acoplado. Factores: {search_factors} | Grados: {search_orders}")

    if isinstance(mask_raster, gu.Raster):
        mask_array = mask_raster.data.filled(False).squeeze()
    else:
        mask_array = np.array(mask_raster).squeeze()

    for order in search_orders:
        print(f"     ► Evaluando Polinomio de Grado {order}...")
        for factor in search_factors:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                dem_temp, stats_temp = coregister_dem_nk_deramp(
                    dem_base, dem_target, mask_raster, 
                    factor_giro=factor, poly_order=order, iterations=iterations
                )
            
            dem_temp_aligned = dem_temp.reproject(dem_base, resampling='bilinear')
            ddem = dem_base - dem_temp_aligned
            ddem_array = ddem.data.squeeze()
            
            rock_diffs = ddem_array[mask_array]
            diffs_clean = rock_diffs[np.isfinite(rock_diffs)]
            
            current_nmad = xdem.spatialstats.nmad(diffs_clean) if len(diffs_clean) > 0 else float('inf')
            print(f"      • Factor {factor}: NMAD = {current_nmad:.4f}m")
            
            tuning_log.append({'poly_order': order, 'factor': factor, 'nmad': current_nmad})

            if current_nmad < best_nmad:
                best_nmad = current_nmad
                best_factor = factor
                best_poly = order
                best_dem = dem_temp_aligned 
                best_stats = stats_temp

    print(f"   🏆 Ganador: Factor {best_factor} (Grado {best_poly}) | NMAD Final: {best_nmad:.4f}m")
    return best_dem, best_stats, best_factor, best_poly, best_nmad, tuning_log