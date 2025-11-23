"""Service for OpenShift installer operations."""

import asyncio
import os
import shutil
from pathlib import Path
from typing import Dict, Any, Tuple, Optional


class OpenShiftService:
    """Service for OpenShift installer operations."""

    @staticmethod
    async def check_installer_binary(install_dir: Optional[str] = None) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Check if openshift-install binary exists.

        Args:
            install_dir: Installation directory (optional)

        Returns:
            Tuple of (exists, path, details)
        """
        details = {}

        # Check in PATH
        installer_path = shutil.which("openshift-install")

        if installer_path:
            # Get version
            try:
                proc = await asyncio.create_subprocess_exec(
                    "openshift-install", "version",
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                stdout, stderr = await proc.communicate()

                if proc.returncode == 0:
                    version_output = stdout.decode().strip()
                    details["version"] = version_output
                    details["path"] = installer_path

                    return True, installer_path, details
                else:
                    details["error"] = stderr.decode()

            except Exception as e:
                details["error"] = str(e)

        # Check in install directory if provided
        if install_dir:
            local_installer = Path(install_dir) / "openshift-install"
            if local_installer.exists():
                details["path"] = str(local_installer)
                return True, str(local_installer), details

        return False, "openshift-install not found", details

    @staticmethod
    async def extract_installer(
        release_image: str,
        output_dir: str = "."
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Extract openshift-install from a release image.

        Args:
            release_image: Release image URL
            output_dir: Directory to extract to

        Returns:
            Tuple of (success, message, details)
        """
        details = {
            "release_image": release_image,
            "output_dir": output_dir
        }

        # Check if oc is available
        oc_path = shutil.which("oc")
        if not oc_path:
            return (
                False,
                "oc command not found. Please install the OpenShift CLI.",
                details
            )

        try:
            # Create output directory
            Path(output_dir).mkdir(parents=True, exist_ok=True)

            # Extract installer
            cmd = [
                "oc", "adm", "release", "extract",
                "--tools",
                f"--to={output_dir}",
                release_image
            ]

            details["command"] = " ".join(cmd)

            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await proc.communicate()

            if proc.returncode == 0:
                output = stdout.decode()
                details["output"] = output

                # Look for the extracted tarball
                tar_files = list(Path(output_dir).glob("openshift-install-*.tar.gz"))

                if tar_files:
                    details["tarball"] = str(tar_files[0])
                    details["next_step"] = f"Extract with: tar -xzf {tar_files[0]} -C {output_dir}"

                    return (
                        True,
                        f"Installer extracted successfully to {output_dir}",
                        details
                    )
                else:
                    return (
                        False,
                        "Extraction succeeded but tarball not found",
                        details
                    )

            else:
                error = stderr.decode()
                details["error"] = error
                return False, f"Failed to extract installer: {error}", details

        except Exception as e:
            details["error"] = str(e)
            return False, f"Error extracting installer: {str(e)}", details

    @staticmethod
    async def create_manifests(
        install_dir: str,
        installer_path: str = "openshift-install"
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Create installation manifests.

        Args:
            install_dir: Installation directory with install-config.yaml
            installer_path: Path to openshift-install binary

        Returns:
            Tuple of (success, message, details)
        """
        details = {"install_dir": install_dir}

        try:
            cmd = [installer_path, "create", "manifests", f"--dir={install_dir}"]
            details["command"] = " ".join(cmd)

            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await proc.communicate()

            if proc.returncode == 0:
                output = stdout.decode() + stderr.decode()
                details["output"] = output

                # Check for manifests directory
                manifests_dir = Path(install_dir) / "manifests"
                if manifests_dir.exists():
                    manifest_files = list(manifests_dir.glob("*.yaml"))
                    details["manifest_count"] = len(manifest_files)
                    details["manifests_dir"] = str(manifests_dir)

                return True, "Manifests created successfully", details

            else:
                error = stderr.decode()
                details["error"] = error
                return False, f"Failed to create manifests: {error}", details

        except Exception as e:
            details["error"] = str(e)
            return False, f"Error creating manifests: {str(e)}", details

    @staticmethod
    async def start_installation(
        install_dir: str,
        installer_path: str = "openshift-install",
        log_level: str = "info"
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Start cluster installation (non-blocking).

        Args:
            install_dir: Installation directory
            installer_path: Path to openshift-install binary
            log_level: Log level (debug, info, warn, error)

        Returns:
            Tuple of (success, message, details)
        """
        details = {
            "install_dir": install_dir,
            "log_level": log_level
        }

        cmd = [
            installer_path,
            "create", "cluster",
            f"--dir={install_dir}",
            f"--log-level={log_level}"
        ]

        details["command"] = " ".join(cmd)
        details["log_file"] = f"{install_dir}/.openshift_install.log"

        return (
            True,
            f"To start installation, run: {' '.join(cmd)}",
            details
        )

    @staticmethod
    async def destroy_cluster(
        install_dir: str,
        installer_path: str = "openshift-install"
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Destroy cluster.

        Args:
            install_dir: Installation directory
            installer_path: Path to openshift-install binary

        Returns:
            Tuple of (success, message, details)
        """
        details = {"install_dir": install_dir}

        cmd = [
            installer_path,
            "destroy", "cluster",
            f"--dir={install_dir}"
        ]

        details["command"] = " ".join(cmd)

        return (
            True,
            f"To destroy cluster, run: {' '.join(cmd)}",
            details
        )

    @staticmethod
    def get_install_log_path(install_dir: str) -> str:
        """Get path to installation log file."""
        return str(Path(install_dir) / ".openshift_install.log")

    @staticmethod
    async def get_cluster_status(install_dir: str) -> Dict[str, Any]:
        """
        Get cluster installation status.

        Args:
            install_dir: Installation directory

        Returns:
            Status information
        """
        install_path = Path(install_dir)
        status = {
            "install_dir": install_dir,
            "exists": install_path.exists()
        }

        if not install_path.exists():
            status["error"] = "Installation directory does not exist"
            return status

        # Check for key files
        config_file = install_path / "install-config.yaml"
        metadata_file = install_path / "metadata.json"
        auth_dir = install_path / "auth"
        log_file = install_path / ".openshift_install.log"

        status["has_config"] = config_file.exists()
        status["has_metadata"] = metadata_file.exists()
        status["has_auth"] = auth_dir.exists()
        status["has_log"] = log_file.exists()

        if log_file.exists():
            status["log_file"] = str(log_file)
            # Get last few lines of log
            try:
                with open(log_file, 'r') as f:
                    lines = f.readlines()
                    status["log_tail"] = ''.join(lines[-10:])
            except Exception as e:
                status["log_error"] = str(e)

        # Check for kubeconfig
        kubeconfig = auth_dir / "kubeconfig"
        if kubeconfig.exists():
            status["kubeconfig"] = str(kubeconfig)
            status["installation_complete"] = True
        else:
            status["installation_complete"] = False

        return status
