"""
Pytest configuration and shared fixtures for Llojetta Coregistration tests.
"""
import pytest
import numpy as np
import rasterio
from rasterio.transform import from_origin
from pathlib import Path
import tempfile
import yaml
import shutil

import xdem
import geoutils as gu


# ============================================================================
# Session-scoped fixtures
# ============================================================================

@pytest.fixture(scope="session")
def temp_config_dir():
    """Create a temporary directory with config files for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)

        # Create config directory
        config_dir = tmpdir / "config"
        config_dir.mkdir()

        # Write settings.yaml
        settings = {
            "project": {"name": "test", "crs": "EPSG:32719"},
            "paths": {
                "raw_rasters_rel": "data/raw",
                "processed_data_rel": "data/processed",
                "outputs_rel": "outputs",
                "stable_rock_mask_rel": "data/masks/stable_rock.shp",
            },
            "parameters": {"pixel_size": 0.1, "nodata": -9999.0},
            "coregistration": {
                "master_epoch": "2017",
                "auto_tune": {"factors": [0.0, 1.0], "poly_orders": [1], "iterations_per_cycle": 1},
            },
        }
        with open(config_dir / "settings.yaml", 'w') as f:
            yaml.dump(settings, f)

        # Create data directories
        (tmpdir / "data" / "raw").mkdir(parents=True)
        (tmpdir / "data" / "processed").mkdir(parents=True)
        (tmpdir / "data" / "masks").mkdir(parents=True)
        (tmpdir / "outputs").mkdir(parents=True)

        yield tmpdir


# ============================================================================
# Synthetic data fixtures
# ============================================================================

@pytest.fixture
def synthetic_dem():
    """Create a synthetic DEM for testing."""
    # Create a simple sloped surface: z = 1000 + 0.01*x + 0.005*y
    height, width = 100, 100
    x = np.arange(width) * 0.1
    y = np.arange(height) * 0.1
    X, Y = np.meshgrid(x, y)
    data = 1000 + 0.01 * X + 0.005 * Y
    data = data.astype(np.float32)

    transform = from_origin(300000, 8000000, 0.1, 0.1)
    crs = "EPSG:32719"

    # Create xdem.DEM
    with tempfile.NamedTemporaryFile(suffix='.tif', delete=False) as f:
        with rasterio.open(
            f.name, 'w', driver='GTiff', height=height, width=width,
            count=1, dtype='float32', crs=crs, transform=transform,
            nodata=-9999,
        ) as dst:
            dst.write(data, 1)

        dem = xdem.DEM(f.name)

    yield dem

    # Cleanup
    try:
        Path(f.name).unlink()
    except:
        pass


@pytest.fixture
def synthetic_dem_shifted(synthetic_dem):
    """Create a synthetic DEM with known shift."""
    data = synthetic_dem.data.copy().squeeze()

    # Apply known shift: dx=2.5, dy=-1.8, dz=0.3
    # Shift in array space (approximate)
    dy_pix = int(-1.8 / 0.1)  # -18 pixels
    dx_pix = int(2.5 / 0.1)   # 25 pixels

    shifted = np.roll(data, shift=(dy_pix, dx_pix), axis=(0, 1))
    shifted = shifted + 0.3  # vertical shift

    transform = synthetic_dem.transform
    crs = synthetic_dem.crs

    with tempfile.NamedTemporaryFile(suffix='.tif', delete=False) as f:
        with rasterio.open(
            f.name, 'w', driver='GTiff', height=100, width=100,
            count=1, dtype='float32', crs=crs, transform=transform,
            nodata=-9999,
        ) as dst:
            dst.write(shifted.astype(np.float32), 1)

        dem = xdem.DEM(f.name)

    yield dem

    try:
        Path(f.name).unlink()
    except:
        pass


@pytest.fixture
def stable_mask(synthetic_dem):
    """Create a stable terrain mask (central region)."""
    mask_data = np.zeros((100, 100), dtype=bool)
    # Central 60x60 region as stable
    mask_data[20:80, 20:80] = True

    transform = synthetic_dem.transform
    crs = synthetic_dem.crs

    with tempfile.NamedTemporaryFile(suffix='.tif', delete=False) as f:
        with rasterio.open(
            f.name, 'w', driver='GTiff', height=100, width=100,
            count=1, dtype='uint8', crs=crs, transform=transform,
            nodata=0,
        ) as dst:
            dst.write(mask_data.astype(np.uint8), 1)

        mask = gu.Raster(f.name)

    yield mask

    try:
        Path(f.name).unlink()
    except:
        pass


@pytest.fixture
def sample_inventory_df():
    """Sample inventory DataFrame for testing."""
    import pandas as pd
    return pd.DataFrame({
        'filename': ['2017_DSM.tif', '2017_Ortho.tif', '2018_DSM.tif', '2018_Ortho.tif', '2020_DSM.tif'],
        'epoch': ['2017', '2017', '2018', '2018', '2020'],
        'product_type': ['dsm', 'ortho', 'dsm', 'ortho', 'dsm'],
        'valid_name': [True, True, True, True, True],
        'exists': [True, True, True, True, True],
        'opened': [True, True, True, True, True],
        'crs': ['EPSG:32719'] * 5,
        'width': [100] * 5,
        'height': [100] * 5,
        'count': [1] * 5,
        'dtype': ['float32'] * 5,
        'nodata': [-9999] * 5,
        'res_x': [0.1] * 5,
        'res_y': [0.1] * 5,
    })


# ============================================================================
# Utility fixtures
# ============================================================================

@pytest.fixture
def temp_dir():
    """Temporary directory that cleans up automatically."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


# ============================================================================
# Markers
# ============================================================================

def pytest_configure(config):
    config.addinivalue_line("markers", "slow: marks tests as slow")
    config.addinivalue_line("markers", "integration: marks tests as integration tests")
    config.addinivalue_line("markers", "notebook: marks tests that require notebook execution")