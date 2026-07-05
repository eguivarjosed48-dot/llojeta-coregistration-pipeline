"""
Tests for raster_inventory module.
"""
import pytest
import pandas as pd
import numpy as np
from pathlib import Path
import tempfile
import rasterio
from rasterio.transform import from_origin
from llojetta_coregistration.io.raster_inventory import (
    parse_raster_name,
    inspect_raster,
    build_raster_inventory,
    add_basic_qa,
    summarize_pairs,
)


class TestParseRasterName:
    """Tests for parse_raster_name function."""

    def test_valid_dsm_name(self):
        result = parse_raster_name("2017_DSM.tif")
        assert result["valid_name"] is True
        assert result["epoch"] == "2017"
        assert result["product_type"] == "dsm"

    def test_valid_ortho_name(self):
        result = parse_raster_name("2025_A_Ortho.tif")
        assert result["valid_name"] is True
        assert result["epoch"] == "2025_A"
        assert result["product_type"] == "ortho"

    def test_invalid_name(self):
        result = parse_raster_name("random_file.tif")
        assert result["valid_name"] is False
        assert result["epoch"] is None
        assert result["product_type"] is None

    def test_case_insensitive(self):
        result = parse_raster_name("2017_dsm.tif")
        assert result["valid_name"] is True
        assert result["product_type"] == "dsm"


class TestInspectRaster:
    """Tests for inspect_raster function."""

    def test_inspect_existing_raster(self, synthetic_dem):
        info = inspect_raster(synthetic_dem.path)
        assert info["exists"] is True
        assert info["opened"] is True
        assert info["crs"] == "EPSG:32719"
        assert info["width"] == 100
        assert info["height"] == 100
        assert info["count"] == 1
        assert info["dtype"] == "float32"
        assert info["nodata"] == -9999

    def test_inspect_nonexistent_raster(self):
        info = inspect_raster(Path("/nonexistent/path.tif"))
        assert info["exists"] is False
        assert info["opened"] is False
        assert info["error"] == "File does not exist"


class TestBuildRasterInventory:
    """Tests for build_raster_inventory function."""

    def test_build_inventory(self, temp_dir_with_rasters):
        df = build_raster_inventory(temp_dir_with_rasters)
        assert len(df) == 3
        assert list(df['epoch']) == ['2017', '2018', '2020']
        assert list(df['product_type']) == ['dsm', 'dsm', 'dsm']
        assert all(df['valid_name'])


class TestAddBasicQA:
    """Tests for add_basic_qa function."""

    def test_add_qa_columns(self, sample_inventory_df):
        df_qa = add_basic_qa(sample_inventory_df)
        assert "qa_ok" in df_qa.columns
        assert all(df_qa["qa_ok"])

    def test_qa_detects_invalid(self):
        df = pd.DataFrame({
            'filename': ['bad.tif'],
            'epoch': [None],
            'product_type': [None],
            'valid_name': [False],
            'exists': [False],
            'opened': [False],
            'crs': [None],
            'width': [0],
            'height': [0],
            'count': [0],
            'dtype': [None],
            'nodata': [None],
            'res_x': [None],
            'res_y': [None],
        })
        df_qa = add_basic_qa(df)
        assert not df_qa["qa_ok"].iloc[0]


class TestSummarizePairs:
    """Tests for summarize_pairs function."""

    def test_complete_pairs(self, sample_inventory_df):
        summary = summarize_pairs(sample_inventory_df)
        assert len(summary) == 3
        assert all(summary["pair_complete"])

    def test_incomplete_pairs(self):
        df = pd.DataFrame({
            'filename': ['2017_DSM.tif', '2017_Ortho.tif', '2018_DSM.tif'],
            'epoch': ['2017', '2017', '2018'],
            'product_type': ['dsm', 'ortho', 'dsm'],
            'valid_name': [True, True, True],
        })
        summary = summarize_pairs(df)
        row_2017 = summary[summary['epoch'] == '2017'].iloc[0]
        row_2018 = summary[summary['epoch'] == '2018'].iloc[0]
        assert row_2017['pair_complete'] is True
        assert row_2018['pair_complete'] is False


# Fixture for test_build_inventory
@pytest.fixture
def temp_dir_with_rasters():
    """Create temp directory with test rasters."""
    import tempfile
    from rasterio.transform import from_origin

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        for epoch in ['2017', '2018', '2020']:
            data = np.random.rand(100, 100).astype(np.float32) * 1000
            with rasterio.open(
                tmpdir / f"{epoch}_DSM.tif", 'w',
                driver='GTiff', height=100, width=100, count=1,
                dtype='float32', crs='EPSG:32719',
                transform=from_origin(300000, 8000000, 0.1, 0.1),
                nodata=-9999,
            ) as dst:
                dst.write(data, 1)
        yield tmpdir