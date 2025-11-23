"""MCP tools for install-config.yaml generation and validation."""

from fastmcp import FastMCP
from typing import Optional, List, Dict, Any
from ..services.validation_service import ValidationService
from ..utils.yaml_handler import YAMLHandler
from ..utils.templates import TemplateManager
from ..config import (
    DEFAULT_CLUSTER_NAME,
    DEFAULT_BASE_DOMAIN,
    DEFAULT_NETWORK_TYPE,
    DEFAULT_CLUSTER_NETWORK_CIDR,
    DEFAULT_CLUSTER_NETWORK_HOST_PREFIX,
    DEFAULT_SERVICE_NETWORK_CIDR,
    DEFAULT_MACHINE_NETWORK_CIDR,
)


def register_config_tools(mcp: FastMCP):
    """Register install-config related MCP tools."""

    @mcp.tool()
    async def validate_install_config(config_yaml: str) -> Dict[str, Any]:
        """
        Validate an install-config.yaml file.

        Args:
            config_yaml: The install-config.yaml content as a string

        Returns:
            Validation results with errors and summary
        """
        is_valid, errors, parsed_config = ValidationService.validate_install_config_yaml(config_yaml)

        result = {
            "valid": is_valid,
            "errors": errors if errors else [],
        }

        if parsed_config:
            result["summary"] = ValidationService.get_config_summary(parsed_config)
            result["config"] = parsed_config

        if is_valid:
            result["message"] = "Configuration is valid!"
        else:
            result["message"] = f"Configuration has {len(errors)} error(s)"

        return result

    @mcp.tool()
    async def generate_install_config(
        cluster_name: str,
        base_domain: str,
        pull_secret: str,
        ssh_key: str,
        api_vip: str,
        ingress_vip: str,
        hosts: List[Dict[str, Any]],
        machine_network_cidr: Optional[str] = None,
        cluster_network_cidr: Optional[str] = None,
        service_network_cidr: Optional[str] = None,
        network_type: Optional[str] = None,
        control_plane_replicas: int = 3,
        worker_replicas: int = 0
    ) -> Dict[str, Any]:
        """
        Generate an install-config.yaml for baremetal IPI.

        Args:
            cluster_name: Name of the cluster
            base_domain: Base domain (e.g., example.com)
            pull_secret: Pull secret content (JSON string)
            ssh_key: SSH public key content
            api_vip: API VIP address
            ingress_vip: Ingress VIP address
            hosts: List of baremetal hosts with BMC configuration
            machine_network_cidr: Machine network CIDR (default: 192.168.1.0/24)
            cluster_network_cidr: Cluster network CIDR (default: 10.128.0.0/14)
            service_network_cidr: Service network CIDR (default: 172.30.0.0/16)
            network_type: Network type (default: OVNKubernetes)
            control_plane_replicas: Number of master nodes (default: 3)
            worker_replicas: Number of worker nodes (default: 0)

        Returns:
            Generated install-config as dictionary and YAML string
        """
        # Use defaults if not provided
        machine_network_cidr = machine_network_cidr or DEFAULT_MACHINE_NETWORK_CIDR
        cluster_network_cidr = cluster_network_cidr or DEFAULT_CLUSTER_NETWORK_CIDR
        service_network_cidr = service_network_cidr or DEFAULT_SERVICE_NETWORK_CIDR
        network_type = network_type or DEFAULT_NETWORK_TYPE

        # Build install-config
        config = {
            "apiVersion": "v1",
            "baseDomain": base_domain,
            "metadata": {
                "name": cluster_name
            },
            "networking": {
                "networkType": network_type,
                "clusterNetwork": [
                    {
                        "cidr": cluster_network_cidr,
                        "hostPrefix": DEFAULT_CLUSTER_NETWORK_HOST_PREFIX
                    }
                ],
                "serviceNetwork": [service_network_cidr],
                "machineNetwork": [
                    {"cidr": machine_network_cidr}
                ]
            },
            "controlPlane": {
                "name": "master",
                "replicas": control_plane_replicas
            },
            "compute": [
                {
                    "name": "worker",
                    "replicas": worker_replicas
                }
            ],
            "platform": {
                "baremetal": {
                    "apiVIPs": [api_vip],
                    "ingressVIPs": [ingress_vip],
                    "hosts": hosts,
                    "provisioningNetwork": "Disabled"
                }
            },
            "pullSecret": pull_secret,
            "sshKey": ssh_key
        }

        # Convert to YAML
        yaml_content = YAMLHandler.yaml_to_str(config)

        return {
            "config": config,
            "yaml": yaml_content,
            "summary": ValidationService.get_config_summary(config)
        }

    @mcp.tool()
    async def get_config_template(template_name: str) -> Dict[str, Any]:
        """
        Get an install-config template.

        Args:
            template_name: Template name (e.g., 'baremetal-ipi-compact', 'baremetal-ipi-ha')

        Returns:
            Template content and metadata
        """
        content = TemplateManager.get_template_content(template_name)

        if content is None:
            available = TemplateManager.list_templates()
            return {
                "error": f"Template '{template_name}' not found",
                "available_templates": available
            }

        description = TemplateManager.get_template_description(template_name)

        return {
            "template_name": template_name,
            "description": description,
            "content": content,
            "usage": "Replace placeholder values (CLUSTER_NAME, BASE_DOMAIN, etc.) with your actual values"
        }

    @mcp.tool()
    async def list_config_templates() -> Dict[str, Any]:
        """
        List all available install-config templates.

        Returns:
            List of templates with descriptions
        """
        templates = TemplateManager.list_templates()

        template_info = []
        for template_name in templates:
            description = TemplateManager.get_template_description(template_name)
            template_info.append({
                "name": template_name,
                "description": description
            })

        return {
            "templates": template_info,
            "count": len(template_info)
        }

    @mcp.tool()
    async def create_baremetal_host_entry(
        name: str,
        role: str,
        bmc_address: str,
        bmc_username: str,
        bmc_password: str,
        boot_mac_address: str,
        root_device_hint: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a baremetal host entry for install-config.yaml.

        Args:
            name: Host name (e.g., 'master-0')
            role: Host role ('master' or 'worker')
            bmc_address: BMC address (e.g., 'redfish://192.168.1.100')
            bmc_username: BMC username
            bmc_password: BMC password
            boot_mac_address: Boot MAC address (e.g., 'aa:bb:cc:dd:ee:ff')
            root_device_hint: Optional root device hint (e.g., '/dev/sda' or 'wwn')

        Returns:
            Host configuration dictionary ready for install-config.yaml
        """
        host_entry = {
            "name": name,
            "role": role,
            "bmc": {
                "address": bmc_address,
                "username": bmc_username,
                "password": bmc_password,
                "disableCertificateVerification": True
            },
            "bootMACAddress": boot_mac_address
        }

        if root_device_hint:
            if root_device_hint.startswith("/dev/"):
                host_entry["rootDeviceHints"] = {"deviceName": root_device_hint}
            elif root_device_hint.startswith("wwn"):
                host_entry["rootDeviceHints"] = {"wwn": root_device_hint}
            else:
                host_entry["rootDeviceHints"] = {"serialNumber": root_device_hint}

        yaml_entry = YAMLHandler.yaml_to_str(host_entry)

        return {
            "host": host_entry,
            "yaml": yaml_entry,
            "usage": "Add this to the 'hosts' array in platform.baremetal section"
        }
