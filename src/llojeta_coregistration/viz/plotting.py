"""
Visualization utilities for coregistration QC and evaluation.
"""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from pathlib import Path
from typing import Optional
import xdem
import geoutils as gu


def plot_coregistration_histograms(
    df_stats,
    slave_dsms,
    dem_master,
    coreg_dir,
    master_epoch,
    mask_array,
    output_path: Path,
    figsize: tuple = (10, 4),
) -> None:
    """
    Plot histogram comparison of elevation differences before/after coregistration.

    Args:
        df_stats: DataFrame with evaluation statistics
        slave_dsms: DataFrame with slave DSM inventory
        dem_master: Master reference DEM
        coreg_dir: Directory with coregistered DEMs
        master_epoch: Master epoch string
        mask_array: Boolean mask array for stable terrain
        output_path: Path to save figure
        figsize: Figure size (width, height per subplot)
    """
    n_epochs = len(df_stats)
    fig, axes = plt.subplots(n_epochs, 1, figsize=(figsize[0], figsize[1] * n_epochs), sharex=False)
    if n_epochs == 1:
        axes = [axes]

    for i, row in df_stats.iterrows():
        epoch = row['Época']
        ax = axes[i]

        # Recalculate dDEMs for this epoch
        raw_path = slave_dsms[slave_dsms['epoch'] == epoch].iloc[0]['path']
        coreg_path = Path(coreg_dir) / f"{epoch}_DSM_coreg_{master_epoch}.tif"

        d_raw = xdem.DEM(raw_path).reproject(dem_master, resampling='bilinear')
        d_cor = xdem.DEM(coreg_path).reproject(dem_master, resampling='bilinear')

        p_before = (d_raw - dem_master).data.squeeze()[mask_array]
        p_after = (d_cor - dem_master).data.squeeze()[mask_array]

        # Plot histograms
        ax.hist(p_before[np.isfinite(p_before)], bins=100, range=(-5, 5),
                alpha=0.5, label=f"Antes (NMAD: {row['NMAD_Antes']}m)", color='red')
        ax.hist(p_after[np.isfinite(p_after)], bins=100, range=(-5, 5),
                alpha=0.6, label=f"Después (NMAD: {row['NMAD_Después']}m)", color='green')

        ax.axvline(0, color='black', linestyle='--', linewidth=1)
        ax.set_title(f"Distribución de Error Vertical en Terreno Estable - Época {epoch}")
        ax.set_xlabel("Diferencia de Elevación (m)")
        ax.set_ylabel("Frecuencia de Píxeles")
        ax.legend(loc='upper right')
        ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()


def plot_spatial_qa_maps(
    df_stats,
    slave_dsms,
    dem_master,
    coreg_dir,
    master_epoch,
    raster_mask,
    output_dir: Path,
    vmin: float = -3,
    vmax: float = 3,
    cmap: str = 'RdBu',
    dpi: int = 200,
) -> list[Path]:
    """
    Generate spatial residual maps (before/after) for each epoch.

    Args:
        df_stats: DataFrame with evaluation statistics
        slave_dsms: DataFrame with slave DSM inventory
        dem_master: Master reference DEM
        coreg_dir: Directory with coregistered DEMs
        master_epoch: Master epoch string
        raster_mask: geoutils.Raster boolean mask
        output_dir: Directory to save maps
        vmin: Minimum value for colormap
        vmax: Maximum value for colormap
        cmap: Colormap name
        dpi: Output DPI

    Returns:
        List of generated map paths
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    generated_paths = []
    norm = TwoSlopeNorm(vmin=vmin, vcenter=0, vmax=vmax)

    for i, row in df_stats.iterrows():
        epoch = row['Época']

        # Load data
        raw_path = slave_dsms[slave_dsms['epoch'] == epoch].iloc[0]['path']
        coreg_path = Path(coreg_dir) / f"{epoch}_DSM_coreg_{master_epoch}.tif"

        d_raw = xdem.DEM(raw_path).reproject(dem_master, resampling='bilinear')
        d_cor = xdem.DEM(coreg_path).reproject(dem_master, resampling='bilinear')

        ddem_before = d_raw - dem_master
        ddem_after = d_cor - dem_master

        # Mask to show only stable terrain
        ddem_before.data.mask = ~raster_mask.data.astype(bool)
        ddem_after.data.mask = ~raster_mask.data.astype(bool)

        # Create figure
        fig, axes = plt.subplots(1, 2, figsize=(16, 6))
        fig.suptitle(f"Distribución Espacial de Residuales en Roca Estable - Época {epoch}", fontsize=14)

        # Before map
        im1 = axes[0].imshow(ddem_before.data.squeeze(), cmap=cmap, norm=norm)
        axes[0].set_title(f"ANTES de Nuth & Kääb (NMAD: {row['NMAD_Antes']}m)")
        axes[0].axis('off')

        # After map
        im2 = axes[1].imshow(ddem_after.data.squeeze(), cmap=cmap, norm=norm)
        axes[1].set_title(f"DESPUÉS del Ajuste (NMAD: {row['NMAD_Después']}m)")
        axes[1].axis('off')

        # Colorbar
        cbar = fig.colorbar(im1, ax=axes.ravel().tolist(), fraction=0.02, pad=0.04)
        cbar.set_label('Diferencia de Elevación $\\Delta z$ (m)')

        # Save
        out_map_path = output_dir / f"QA_Map_{epoch}_vs_{master_epoch}.png"
        plt.savefig(out_map_path, dpi=dpi, bbox_inches='tight')
        plt.close()

        generated_paths.append(out_map_path)

    return generated_paths


def plot_tuning_results(tuning_log: list[dict], output_path: Path) -> None:
    """
    Plot auto-tuning results (NMAD vs factor for each polynomial order).

    Args:
        tuning_log: List of dicts with keys poly_order, factor, nmad
        output_path: Path to save figure
    """
    import pandas as pd

    df = pd.DataFrame(tuning_log)

    fig, ax = plt.subplots(figsize=(8, 5))

    for order in sorted(df['poly_order'].unique()):
        subset = df[df['poly_order'] == order].sort_values('factor')
        ax.plot(subset['factor'], subset['nmad'], 'o-', label=f'Order {order}')

    ax.set_xlabel('Deramp Factor')
    ax.set_ylabel('NMAD (m)')
    ax.set_title('Auto-tuning Results: NMAD vs Deramp Factor')
    ax.legend()
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()