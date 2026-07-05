"""
Processing module for Llojetta Coregistration Pipeline.
"""
from llojetta_coregistration.processing.coregistration_nk import (
    CoregistrationResult,
    amplify_deramp_parameters,
    coregister_dem_nk_deramp,
    optimize_deramp_factor,
    extract_translation_vector,
    apply_translation_to_ortho,
)

__all__ = [
    "CoregistrationResult",
    "amplify_deramp_parameters",
    "coregister_dem_nk_deramp",
    "optimize_deramp_factor",
    "extract_translation_vector",
    "apply_translation_to_ortho",
]