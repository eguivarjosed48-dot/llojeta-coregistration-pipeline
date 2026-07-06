"""
Single entry point notebooks use to figure out "where am I running, and
where is my data". Replaces the Colab/local detection block that used to be
copy-pasted at the top of every notebook.

Data location resolution order:
  1. Google Colab      -> mounts Drive, repo root from LLOJETA_COLAB_ROOT (or a default).
  2. LLOJETA_DATA_ROOT  -> env var pointing at a local mount of the data lake
                           (e.g. a Samba/NFS share on your own server). See .env.example.
  3. Fallback           -> the relative paths declared in config/settings.yaml.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import yaml

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def _in_colab() -> bool:
    try:
        import google.colab  # noqa: F401
        return True
    except ImportError:
        return False


class Paths:
    def __init__(self, repo_root: Path | str | None = None):
        self.in_colab = _in_colab()

        if self.in_colab:
            from google.colab import drive
            drive.mount("/content/drive")
            repo_root = os.environ.get(
                "LLOJETA_COLAB_ROOT",
                "/content/drive/MyDrive/geo_projects/llojeta-glacier-coregistration",
            )
        elif repo_root is None:
            cwd = Path.cwd()
            repo_root = cwd.parent if cwd.name == "notebooks" else cwd

        self.root = Path(repo_root)
        os.chdir(self.root)

        # Kept for compatibility with environments where the package hasn't
        # been pip-installed (e.g. a fresh Colab runtime).
        src_path = str(self.root / "src")
        if src_path not in sys.path:
            sys.path.append(src_path)

        config_file = self.root / "config" / "settings.yaml"
        if not config_file.exists():
            raise FileNotFoundError(f"No se encontró la configuración en: {config_file}")

        with open(config_file, "r", encoding="utf-8") as f:
            self.config = yaml.safe_load(f)

        self.cfg_paths = self.config["paths"]
        self._data_root_override = os.environ.get("LLOJETA_DATA_ROOT") or None

    def _resolve(self, key: str, override_subdir: str) -> Path:
        if self._data_root_override:
            return (Path(self._data_root_override) / override_subdir).resolve()
        return (self.root / self.cfg_paths[key]).resolve()

    def raw(self) -> Path:
        return self._resolve("raw_rasters", "01_raw")

    def processed(self) -> Path:
        return self._resolve("processed_data", "02_processed")

    def outputs(self) -> Path:
        # NOTE: the original module read `self.cfg_paths["outputs_dir"]`, a key
        # that never existed in settings.yaml (it's just "outputs"). That made
        # every call to .outputs() raise a KeyError. Fixed here.
        return self._resolve("outputs", "03_outputs")
