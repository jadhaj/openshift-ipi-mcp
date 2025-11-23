"""MCP tools for cluster lifecycle operations."""

from fastmcp import FastMCP
from typing import Dict, Any, Optional
from ..services.openshift_service import OpenShiftService


def register_cluster_tools(mcp: FastMCP):
    """Register cluster lifecycle MCP tools."""

    @mcp.tool()
    async def check_installer_binary(
        install_dir: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Check if openshift-install binary is available.

        Args:
            install_dir: Optional installation directory to check for local binary

        Returns:
            Binary existence check results
        """
        exists, path, details = await OpenShiftService.check_installer_binary(install_dir)

        return {
            "exists": exists,
            "path": path if exists else None,
            "details": details,
            "message": f"Found installer at {path}" if exists else "Installer not found"
        }

    @mcp.tool()
    async def extract_openshift_installer(
        release_image: str,
        output_dir: str = "."
    ) -> Dict[str, Any]:
        """
        Extract openshift-install binary from a release image.

        Args:
            release_image: OpenShift release image URL (e.g., 'quay.io/openshift-release-dev/ocp-release:4.17.0-x86_64')
            output_dir: Directory to extract installer to (default: current directory)

        Returns:
            Extraction results and next steps
        """
        success, message, details = await OpenShiftService.extract_installer(
            release_image, output_dir
        )

        return {
            "success": success,
            "message": message,
            "details": details
        }

    @mcp.tool()
    async def create_installation_manifests(
        install_dir: str,
        installer_path: str = "openshift-install"
    ) -> Dict[str, Any]:
        """
        Create Kubernetes manifests from install-config.yaml.

        Args:
            install_dir: Installation directory containing install-config.yaml
            installer_path: Path to openshift-install binary (default: 'openshift-install')

        Returns:
            Manifest creation results
        """
        success, message, details = await OpenShiftService.create_manifests(
            install_dir, installer_path
        )

        return {
            "success": success,
            "message": message,
            "details": details
        }

    @mcp.tool()
    async def prepare_cluster_installation(
        install_dir: str,
        installer_path: str = "openshift-install",
        log_level: str = "info"
    ) -> Dict[str, Any]:
        """
        Prepare cluster installation command.

        This tool doesn't actually start the installation (which can take 30-60 minutes),
        but provides the command to run.

        Args:
            install_dir: Installation directory
            installer_path: Path to openshift-install binary (default: 'openshift-install')
            log_level: Log level (debug, info, warn, error)

        Returns:
            Installation command and information
        """
        success, message, details = await OpenShiftService.start_installation(
            install_dir, installer_path, log_level
        )

        return {
            "ready": success,
            "command": details.get("command"),
            "log_file": details.get("log_file"),
            "message": message,
            "note": "Run the command manually to start installation. It will take 30-60 minutes to complete.",
            "monitoring": f"Monitor progress with: tail -f {details.get('log_file')}"
        }

    @mcp.tool()
    async def prepare_cluster_destroy(
        install_dir: str,
        installer_path: str = "openshift-install"
    ) -> Dict[str, Any]:
        """
        Prepare cluster destroy command.

        This tool provides the command to destroy the cluster.
        Use with caution - this will delete the entire cluster!

        Args:
            install_dir: Installation directory
            installer_path: Path to openshift-install binary (default: 'openshift-install')

        Returns:
            Destroy command and information
        """
        success, message, details = await OpenShiftService.destroy_cluster(
            install_dir, installer_path
        )

        return {
            "ready": success,
            "command": details.get("command"),
            "message": message,
            "warning": "This will permanently delete the cluster and all its resources!",
            "note": "Review the installation directory before proceeding"
        }

    @mcp.tool()
    async def get_installation_status(install_dir: str) -> Dict[str, Any]:
        """
        Get cluster installation status.

        Args:
            install_dir: Installation directory

        Returns:
            Installation status and progress
        """
        status = await OpenShiftService.get_cluster_status(install_dir)

        return status

    @mcp.tool()
    async def get_installation_logs(
        install_dir: str,
        lines: int = 50
    ) -> Dict[str, Any]:
        """
        Get recent installation log entries.

        Args:
            install_dir: Installation directory
            lines: Number of recent lines to retrieve (default: 50)

        Returns:
            Recent log entries
        """
        log_file = OpenShiftService.get_install_log_path(install_dir)

        try:
            with open(log_file, 'r') as f:
                all_lines = f.readlines()
                recent_lines = all_lines[-lines:] if len(all_lines) > lines else all_lines

            return {
                "log_file": log_file,
                "lines_shown": len(recent_lines),
                "total_lines": len(all_lines),
                "logs": ''.join(recent_lines)
            }

        except FileNotFoundError:
            return {
                "error": f"Log file not found: {log_file}",
                "message": "Installation may not have started yet"
            }
        except Exception as e:
            return {
                "error": str(e)
            }
