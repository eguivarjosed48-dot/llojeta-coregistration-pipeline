import pytest

pytest.importorskip("xdem")

from llojeta_coreg.coregistration_nk import amplify_deramp_parameters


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
