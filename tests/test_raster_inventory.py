import pandas as pd

from llojeta_coreg.raster_inventory import parse_raster_name, summarize_pairs


def test_parse_raster_name_valid_dsm():
    result = parse_raster_name("2023_DSM.tif")
    assert result["valid_name"] is True
    assert result["epoch"] == "2023"
    assert result["product_type"] == "dsm"


def test_parse_raster_name_valid_ortho_with_suffix():
    result = parse_raster_name("2025_B_Ortho.tif")
    assert result["valid_name"] is True
    assert result["epoch"] == "2025_B"
    assert result["product_type"] == "ortho"


def test_parse_raster_name_valid_dsm_with_export_suffix():
    result = parse_raster_name("2024_DSM_merge.tif")
    assert result["valid_name"] is True
    assert result["epoch"] == "2024"
    assert result["product_type"] == "dsm"


def test_parse_raster_name_invalid():
    result = parse_raster_name("random_file.tif")
    assert result["valid_name"] is False
    assert result["epoch"] is None
    assert result["product_type"] is None


def test_summarize_pairs_flags_incomplete_epoch():
    df = pd.DataFrame(
        [
            {"epoch": "2017", "product_type": "dsm"},
            {"epoch": "2017", "product_type": "ortho"},
            {"epoch": "2020", "product_type": "dsm"},  # missing ortho
        ]
    )
    summary = summarize_pairs(df, expected_epochs=["2017", "2020"])
    row_2017 = summary.set_index("epoch").loc["2017"]
    row_2020 = summary.set_index("epoch").loc["2020"]

    assert bool(row_2017["pair_complete"]) is True
    assert bool(row_2020["pair_complete"]) is False
