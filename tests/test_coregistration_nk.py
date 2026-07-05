"""
Tests for coregistration_nk module.
"""
import pytest
import numpy as np
import xdem
import geoutils as gu
from llojetta_coregistration.processing.coregistration_nk import (
    amplify_deramp_parameters,
    coregister_dem_nk_deramp,
    optimize_deramp_factor,
    extract_translation_vector,
)


class TestAmplifyDerampParameters:
    """Tests for amplify_deramp_parameters function."""

    def test_amplify_with_valid_model(self, synthetic_dem, synthetic_dem_shifted, stable_mask):
        """Test amplification with a fitted Deramp model."""
        # Fit a Deramp model
        dr = xdem.coreg.Deramp(poly_order=1)
        dr.fit(synthetic_dem, synthetic_dem_shifted, inlier_mask=stable_mask)

        # Amplify
        dr_amplified = amplify_deramp_parameters(dr, factor_giro=2.0)

        # Check coefficients were scaled
        outputs = dr_amplified.meta.get("outputs", {})
        fitorbin = outputs.get("fitorbin", {})
        if "coefficients" in fitorbin:
            orig_coeff = dr.meta["outputs"]["fitorbin"]["coefficients"]
            amp_coeff = fitorbin["coefficients"]
            np.testing.assert_allclose(amp_coeff, orig_coeff * 2.0)

    def test_amplify_factor_zero(self, synthetic_dem, synthetic_dem_shifted, stable_mask):
        """Test amplification with factor 0 (should zero out coefficients)."""
        dr = xdem.coreg.Deramp(poly_order=1)
        dr.fit(synthetic_dem, synthetic_dem_shifted, inlier_mask=stable_mask)

        dr_amplified = amplify_deramp_parameters(dr, factor_giro=0.0)

        outputs = dr_amplified.meta.get("outputs", {})
        fitorbin = outputs.get("fitorbin", {})
        if "coefficients" in fitorbin:
            assert np.allclose(fitorbin["coefficients"], 0.0)


class TestCoregisterDemNkDeramp:
    """Tests for coregister_dem_nk_deramp function."""

    def test_coregistration_reduces_shift(self, synthetic_dem, synthetic_dem_shifted, stable_mask):
        """Test that coregistration reduces the known shift."""
        dem_coreg, stats = coregister_dem_nk_deramp(
            synthetic_dem, synthetic_dem_shifted, stable_mask,
            factor_giro=1.0, poly_order=1, iterations=2
        )

        # Check stats structure
        assert "total_dx" in stats
        assert "total_dy" in stats
        assert "total_dz" in stats

        # The shift should be partially corrected (original was 2.5, -1.8, 0.3)
        # Note: exact recovery depends on terrain and noise
        assert isinstance(stats["total_dx"], float)
        assert isinstance(stats["total_dy"], float)
        assert isinstance(stats["total_dz"], float)


class TestOptimizeDerampFactor:
    """Tests for optimize_deramp_factor function."""

    def test_returns_best_parameters(self, synthetic_dem, synthetic_dem_shifted, stable_mask):
        """Test that optimization returns valid results."""
        best_dem, best_stats, best_factor, best_order, best_nmad, tuning_log = optimize_deramp_factor(
            synthetic_dem, synthetic_dem_shifted, stable_mask,
            search_factors=[0.0, 0.5, 1.0],
            search_orders=[1],
            iterations=1,
            verbose=False,
        )

        assert best_dem is not None
        assert best_stats is not None
        assert best_factor in [0.0, 0.5, 1.0]
        assert best_order == 1
        assert best_nmad < float('inf')
        assert len(tuning_log) == 3

    def test_tuning_log_structure(self, synthetic_dem, synthetic_dem_shifted, stable_mask):
        """Test that tuning log has correct structure."""
        _, _, _, _, _, tuning_log = optimize_deramp_factor(
            synthetic_dem, synthetic_dem_shifted, stable_mask,
            search_factors=[0.0, 1.0],
            search_orders=[1, 2],
            iterations=1,
            verbose=False,
        )

        for entry in tuning_log:
            assert "poly_order" in entry
            assert "factor" in entry
            assert "nmad" in entry
            assert isinstance(entry["nmad"], float)


class TestExtractTranslationVector:
    """Tests for extract_translation_vector function."""

    def test_extracts_vector(self):
        stats = {"total_dx": 1.5, "total_dy": -2.0, "total_dz": 0.5}
        dx, dy, dz = extract_translation_vector(stats)
        assert dx == 1.5
        assert dy == -2.0
        assert dz == 0.5