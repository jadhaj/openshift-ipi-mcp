"""YAML handling utilities."""

import yaml
from typing import Dict, Any
from pathlib import Path


class YAMLHandler:
    """Utility for YAML file operations."""

    @staticmethod
    def load_yaml(file_path: str) -> Dict[str, Any]:
        """Load YAML file."""
        with open(file_path, 'r') as f:
            return yaml.safe_load(f)

    @staticmethod
    def save_yaml(data: Dict[str, Any], file_path: str) -> None:
        """Save data to YAML file."""
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)

        with open(file_path, 'w') as f:
            yaml.dump(data, f, default_flow_style=False, sort_keys=False)

    @staticmethod
    def yaml_to_str(data: Dict[str, Any]) -> str:
        """Convert dictionary to YAML string."""
        return yaml.dump(data, default_flow_style=False, sort_keys=False)

    @staticmethod
    def str_to_yaml(yaml_str: str) -> Dict[str, Any]:
        """Convert YAML string to dictionary."""
        return yaml.safe_load(yaml_str)
