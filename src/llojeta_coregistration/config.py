"""
Configuration management for Llojetta Coregistration Pipeline.

Uses pydantic-settings to load settings.yaml + settings.local.yaml
with type validation and environment-aware path resolution.
"""
from pathlib import Path
from typing import List, Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class PathsConfig(BaseSettings):
    """Path configuration - resolved relative to repo root."""
    model_config = SettingsConfigDict(extra="ignore")

    raw_rasters_rel: str = "data/raw"
    processed_data_rel: str = "data/processed"
    outputs_rel: str = "outputs"
    stable_rock_mask_rel: str = "data/masks/stable_rock.shp"

    @property
    def repo_root(self) -> Path:
        """Repository root directory."""
        return Path(__file__).parent.parent.parent.parent

    @property
    def raw_rasters(self) -> Path:
        return (self.repo_root / self.raw_rasters_rel).resolve()

    @property
    def processed_data(self) -> Path:
        return (self.repo_root / self.processed_data_rel).resolve()

    @property
    def outputs(self) -> Path:
        return (self.repo_root / self.outputs_rel).resolve()

    @property
    def stable_rock_mask(self) -> Path:
        return (self.repo_root / self.stable_rock_mask_rel).resolve()


class ParametersConfig(BaseSettings):
    """Global photogrammetric parameters."""
    model_config = SettingsConfigDict(extra="ignore")

    pixel_size: float = 0.1
    nodata: float = -9999.0


class AutoTuneConfig(BaseSettings):
    """Auto-tuning search space for Deramp optimization."""
    model_config = SettingsConfigDict(extra="ignore")

    factors: List[float] = Field(default=[0.0, 0.5, 1.0, 1.2, 1.5, 1.8, 2.0])
    poly_orders: List[int] = Field(default=[1, 2])
    iterations_per_cycle: int = 2


class QualityConfig(BaseSettings):
    """Quality thresholds for coregistration evaluation."""
    model_config = SettingsConfigDict(extra="ignore")

    nmad_threshold_m: float = 1.0
    bias_threshold_m: float = 0.1


class CoregistrationConfig(BaseSettings):
    """Coregistration-specific configuration."""
    model_config = SettingsConfigDict(extra="ignore")

    master_epoch: str = "2017"
    auto_tune: AutoTuneConfig = Field(default_factory=AutoTuneConfig)
    quality: QualityConfig = Field(default_factory=QualityConfig)


class OutputsConfig(BaseSettings):
    """Output file naming patterns."""
    model_config = SettingsConfigDict(extra="ignore")

    coregistered_dem_pattern: str = "{epoch}_DSM_coreg_{master}.tif"
    coregistered_ortho_pattern: str = "{epoch}_Ortofoto_coreg_{master}.tif"
    qa_report_name: str = "QA_Coregistration_Report_{master}.md"
    evaluation_plots_dir: str = "evaluation_plots"
    spatial_qa_maps_dir: str = "spatial_qa_maps"


class ProjectConfig(BaseSettings):
    """Project metadata."""
    model_config = SettingsConfigDict(extra="ignore")

    name: str = "llojeta-coregistration"
    location: str = "Glaciar Llojeta, Cordillera Real, Bolivia"
    crs: str = "EPSG:32719"


class Settings(BaseSettings):
    """Main settings container - loads from YAML files."""
    model_config = SettingsConfigDict(
        yaml_file=[
            "config/settings.yaml",
            "config/settings.local.yaml",
        ],
        yaml_file_encoding="utf-8",
        extra="ignore",
        nested_model_default_partial_update=True,
    )

    project: ProjectConfig = Field(default_factory=ProjectConfig)
    paths: PathsConfig = Field(default_factory=PathsConfig)
    parameters: ParametersConfig = Field(default_factory=ParametersConfig)
    coregistration: CoregistrationConfig = Field(default_factory=CoregistrationConfig)
    outputs: OutputsConfig = Field(default_factory=OutputsConfig)


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get the global settings instance."""
    return settings


def resolve_path(path_str: str) -> Path:
    """Resolve a path string relative to repo root."""
    repo_root = Path(__file__).parent.parent.parent.parent
    return (repo_root / path_str).resolve()