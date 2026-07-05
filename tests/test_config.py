"""
Tests for config module.
"""
import pytest
from pathlib import Path
import tempfile
import yaml
from llojetta_coregistration.config import Settings, PathsConfig, ParametersConfig


class TestSettings:
    """Tests for Settings class."""

    def test_load_default_settings(self, temp_config_dir):
        """Test loading settings from default YAML."""
        import os
        os.chdir(temp_config_dir)

        settings = Settings()
        assert settings.project.name == "test"
        assert settings.project.crs == "EPSG:32719"
        assert settings.parameters.pixel_size == 0.1
        assert settings.coregistration.master_epoch == "2017"
        assert settings.coregistration.auto_tune.factors == [0.0, 1.0]

    def test_paths_resolve_relative_to_repo(self, temp_config_dir):
        """Test that paths are resolved relative to repo root."""
        import os
        os.chdir(temp_config_dir)

        settings = Settings()
        # Paths should be absolute and under repo root
        assert settings.paths.raw_rasters.is_absolute()
        assert "data/raw" in str(settings.paths.raw_rasters)

    def test_local_overrides(self, temp_config_dir):
        """Test that settings.local.yaml overrides settings.yaml."""
        import os
        os.chdir(temp_config_dir)

        # Write override
        local_config = {"parameters": {"pixel_size": 0.5}}
        with open(temp_config_dir / "config" / "settings.local.yaml", 'w') as f:
            yaml.dump(local_config, f)

        settings = Settings()
        assert settings.parameters.pixel_size == 0.5


class TestPathsConfig:
    """Tests for PathsConfig."""

    def test_repo_root_detection(self, temp_config_dir):
        """Test repo root detection."""
        import os
        os.chdir(temp_config_dir)

        paths = PathsConfig()
        assert paths.repo_root == temp_config_dir

    def test_path_properties(self, temp_config_dir):
        """Test path property resolution."""
        import os
        os.chdir(temp_config_dir)

        paths = PathsConfig(raw_rasters_rel="custom/raw")
        assert paths.raw_rasters == (temp_config_dir / "custom/raw").resolve()


# The temp_config_dir fixture is defined in conftest.py