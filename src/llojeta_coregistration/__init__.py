"""
Llojetta Coregistration Pipeline

A modular DEM co-registration pipeline for Glaciar Llojeta
using Nuth & Kääb (2011) with Deramp optimization and QC.
"""
from importlib.metadata import version, PackageNotFoundError

try:
    __version__ = version("llojeta-coregistration")
except PackageNotFoundError:
    __version__ = "0.1.0-dev"

__author__ = "José M. Eguivar"
__email__ = "eguivar.jose.d48@gmail.com"
__license__ = "MIT"

# Main exports
from llojetta_coregistration.config import settings, get_settings, resolve_path

__all__ = [
    "__version__",
    "__author__",
    "__email__",
    "__license__",
    "settings",
    "get_settings",
    "resolve_path",
]