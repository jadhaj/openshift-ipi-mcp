"""Configuration constants for the IPI Provisioner MCP server."""

import os
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# OpenShift Release Configuration
DEFAULT_RELEASE_IMAGE = os.environ.get(
    "OPENSHIFT_RELEASE_IMAGE",
    "quay.io/openshift-release-dev/ocp-release:4.17.0-x86_64"
)

# Installation Defaults
DEFAULT_CLUSTER_NAME = "openshift"
DEFAULT_BASE_DOMAIN = "example.com"
DEFAULT_NETWORK_TYPE = "OVNKubernetes"

# Baremetal Platform Defaults
DEFAULT_API_VIP = ""
DEFAULT_INGRESS_VIP = ""
DEFAULT_PROVISIONING_NETWORK = "Disabled"

# Network Defaults
DEFAULT_CLUSTER_NETWORK_CIDR = "10.128.0.0/14"
DEFAULT_CLUSTER_NETWORK_HOST_PREFIX = 23
DEFAULT_SERVICE_NETWORK_CIDR = "172.30.0.0/16"
DEFAULT_MACHINE_NETWORK_CIDR = "192.168.1.0/24"

# BMC Configuration
BMC_TIMEOUT = 30  # seconds
REDFISH_DEFAULT_PORT = 443
IPMI_DEFAULT_PORT = 623

# Supported BMC Types
SUPPORTED_BMC_TYPES = ["redfish", "redfish-virtualmedia", "ipmi", "idrac-virtualmedia"]

# Supported Network Types
SUPPORTED_NETWORK_TYPES = ["OVNKubernetes", "OpenShiftSDN"]

# Installation Monitoring
INSTALL_CHECK_INTERVAL = 30  # seconds
INSTALL_TIMEOUT = 3600  # 1 hour default timeout


def get_release_image() -> str:
    """Get the OpenShift release image to use."""
    return os.environ.get("OPENSHIFT_RELEASE_IMAGE", DEFAULT_RELEASE_IMAGE)


def get_pull_secret_path() -> str | None:
    """Get path to pull secret file."""
    return os.environ.get("PULL_SECRET_PATH")


def get_ssh_key_path() -> str | None:
    """Get path to SSH public key."""
    return os.environ.get("SSH_KEY_PATH", os.path.expanduser("~/.ssh/id_rsa.pub"))


def validate_required_config() -> None:
    """Validate configuration and log warnings for missing optional settings."""

    release_image = get_release_image()
    logger.info(f"Default OpenShift release image: {release_image}")

    pull_secret = get_pull_secret_path()
    if not pull_secret:
        logger.warning(
            "PULL_SECRET_PATH environment variable is not set. "
            "You'll need to provide pull secret content when generating configs."
        )
    else:
        logger.info(f"Pull secret path: {pull_secret}")

    ssh_key = get_ssh_key_path()
    if ssh_key and os.path.exists(ssh_key):
        logger.info(f"SSH key path: {ssh_key}")
    else:
        logger.warning(
            f"SSH key not found at {ssh_key}. "
            "You may need to provide SSH key content manually."
        )
