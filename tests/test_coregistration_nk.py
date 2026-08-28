import pytest

pytest.importorskip("xdem")

from llojeta_coreg.coregistration_nk import amplify_deramp_parameters, choose_final_product


class _FakeDeramp:
    """Duck-typed stand-in for an xdem.coreg.Deramp model: only the .meta
    dict structure that amplify_deramp_parameters actually reads/writes."""

    def __init__(self, meta):
        self.meta = meta


def test_amplify_deramp_parameters_scales_fit_params():
    model = _FakeDeramp({"outputs": {"fitorbin": {"fit_params": [1.0, 2.0, 3.0]}}})
    amplify_deramp_parameters(model, factor_giro=2.0)
    assert list(model.meta["outputs"]["fitorbin"]["fit_params"]) == [2.0, 4.0, 6.0]


def test_amplify_deramp_parameters_zero_factor_zeroes_params():
    model = _FakeDeramp({"outputs": {"fitorbin": {"coefficients": [1.0, -1.0]}}})
    amplify_deramp_parameters(model, factor_giro=0.0)
    assert list(model.meta["outputs"]["fitorbin"]["coefficients"]) == [0.0, 0.0]


def test_amplify_deramp_parameters_missing_outputs_is_noop():
    model = _FakeDeramp({})
    result = amplify_deramp_parameters(model, factor_giro=2.0)
    assert result is model
    assert result.meta == {}


def test_amplify_deramp_parameters_missing_fitorbin_is_noop():
    model = _FakeDeramp({"outputs": {}})
    result = amplify_deramp_parameters(model, factor_giro=2.0)
    assert result.meta == {"outputs": {}}


def test_choose_final_product_adopts_correction_when_it_wins():
    final_dem, applied, final_nmad = choose_final_product(
        nmad_raw=0.60, dem_raw_aligned="raw_dem",
        nmad_corrected=0.20, dem_corrected="corrected_dem",
    )
    assert final_dem == "corrected_dem"
    assert applied is True
    assert final_nmad == 0.20


def test_choose_final_product_falls_back_to_raw_when_correction_is_worse():
    # Regression case: Llojeta terrestrial 2016_A vs 2017 — NK+deramp (0.531m)
    # was worse than the untouched raw DSM (0.399m) over stable terrain.
    final_dem, applied, final_nmad = choose_final_product(
        nmad_raw=0.399, dem_raw_aligned="raw_dem",
        nmad_corrected=0.531, dem_corrected="corrected_dem",
    )
    assert final_dem == "raw_dem"
    assert applied is False
    assert final_nmad == 0.399


def test_choose_final_product_ties_favor_raw():
    # Equal NMAD: prefer the simpler, unmodified product rather than
    # adopting a correction that provided no measurable benefit.
    final_dem, applied, final_nmad = choose_final_product(
        nmad_raw=0.40, dem_raw_aligned="raw_dem",
        nmad_corrected=0.40, dem_corrected="corrected_dem",
    )
    assert final_dem == "raw_dem"
    assert applied is False
