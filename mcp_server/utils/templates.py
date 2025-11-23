"""Template management for install-config.yaml."""

from pathlib import Path
from typing import Dict, Any, Optional
import os


class TemplateManager:
    """Manager for install-config templates."""

    TEMPLATES_DIR = Path(__file__).parent.parent.parent / "templates"

    @staticmethod
    def get_template_path(template_name: str) -> Path:
        """Get path to a template file."""
        return TemplateManager.TEMPLATES_DIR / f"{template_name}.yaml"

    @staticmethod
    def list_templates() -> list[str]:
        """List available templates."""
        if not TemplateManager.TEMPLATES_DIR.exists():
            return []

        templates = []
        for template_file in TemplateManager.TEMPLATES_DIR.glob("*.yaml"):
            templates.append(template_file.stem)

        return sorted(templates)

    @staticmethod
    def get_template_content(template_name: str) -> Optional[str]:
        """Get template content as string."""
        template_path = TemplateManager.get_template_path(template_name)

        if not template_path.exists():
            return None

        with open(template_path, 'r') as f:
            return f.read()

    @staticmethod
    def get_template_description(template_name: str) -> str:
        """Get description of a template."""
        descriptions = {
            "baremetal-ipi-compact": "Compact cluster - 3 masters (also workers), 0 dedicated workers",
            "baremetal-ipi-ha": "High Availability - 3 masters, 2+ workers",
            "baremetal-ipi-basic": "Basic configuration - 3 masters, minimal config",
        }
        return descriptions.get(template_name, "No description available")
