"""Service for validating install-config.yaml files."""

import yaml
import json
from typing import Dict, Any, List, Tuple
from ..models.install_config import InstallConfig
from ..models.network import NetworkConfig, ClusterNetwork, ServiceNetwork, MachineNetwork
from pydantic import ValidationError


class ValidationService:
    """Service for validating OpenShift install configurations."""

    @staticmethod
    def validate_install_config_yaml(config_content: str) -> Tuple[bool, List[str], Dict[str, Any] | None]:
        """
        Validate install-config.yaml content.

        Args:
            config_content: YAML content as string

        Returns:
            Tuple of (is_valid, errors, parsed_config)
        """
        errors = []
        parsed_config = None

        try:
            # Parse YAML
            config_dict = yaml.safe_load(config_content)
            if not config_dict:
                return False, ["Empty configuration file"], None

            # Validate using Pydantic model
            try:
                install_config = InstallConfig(**config_dict)
                parsed_config = config_dict

                # Additional validation rules
                additional_errors = ValidationService._validate_cluster_topology(install_config)
                errors.extend(additional_errors)

                # Validate network configuration
                network_errors = ValidationService._validate_networks(install_config)
                errors.extend(network_errors)

                # Validate baremetal platform
                if install_config.platform.baremetal:
                    bm_errors = ValidationService._validate_baremetal_platform(install_config)
                    errors.extend(bm_errors)

            except ValidationError as e:
                for error in e.errors():
                    field = '.'.join(str(loc) for loc in error['loc'])
                    errors.append(f"{field}: {error['msg']}")

        except yaml.YAMLError as e:
            errors.append(f"YAML parsing error: {str(e)}")
        except Exception as e:
            errors.append(f"Unexpected error: {str(e)}")

        is_valid = len(errors) == 0
        return is_valid, errors, parsed_config

    @staticmethod
    def _validate_cluster_topology(config: InstallConfig) -> List[str]:
        """Validate cluster topology (master/worker counts)."""
        errors = []

        # Get control plane count
        cp_replicas = config.controlPlane.replicas

        # Valid control plane counts: 1 (single master), 3 (HA), or 5 (large HA)
        if cp_replicas not in [1, 3, 5]:
            errors.append(
                f"Control plane replicas must be 1, 3, or 5. Got: {cp_replicas}"
            )

        # For single master cluster, ensure worker count is 0
        if cp_replicas == 1:
            for compute in config.compute:
                if compute.replicas > 0:
                    errors.append(
                        "Single master cluster requires 0 worker nodes. "
                        f"Got {compute.replicas} workers."
                    )

        # Validate we have enough hosts defined for baremetal
        if config.platform.baremetal:
            total_required = cp_replicas + sum(c.replicas for c in config.compute)
            total_hosts = len(config.platform.baremetal.hosts)

            if total_hosts < total_required:
                errors.append(
                    f"Not enough hosts defined. Required: {total_required}, "
                    f"Defined: {total_hosts}"
                )

            # Count masters and workers in host list
            master_count = sum(1 for h in config.platform.baremetal.hosts if h.role == 'master')
            worker_count = sum(1 for h in config.platform.baremetal.hosts if h.role == 'worker')

            if master_count != cp_replicas:
                errors.append(
                    f"Master host count ({master_count}) doesn't match "
                    f"controlPlane.replicas ({cp_replicas})"
                )

            expected_workers = sum(c.replicas for c in config.compute)
            if worker_count != expected_workers:
                errors.append(
                    f"Worker host count ({worker_count}) doesn't match "
                    f"compute replicas ({expected_workers})"
                )

        return errors

    @staticmethod
    def _validate_networks(config: InstallConfig) -> List[str]:
        """Validate network configuration."""
        errors = []

        try:
            # Build NetworkConfig for validation
            cluster_nets = [
                ClusterNetwork(cidr=cn.cidr, hostPrefix=cn.hostPrefix)
                for cn in config.networking.clusterNetwork
            ]

            service_nets = [
                ServiceNetwork(cidr=sn)
                for sn in config.networking.serviceNetwork
            ]

            machine_nets = [
                MachineNetwork(cidr=mn.cidr)
                for mn in config.networking.machineNetwork
            ]

            net_config = NetworkConfig(
                cluster_networks=cluster_nets,
                service_networks=service_nets,
                machine_networks=machine_nets,
                network_type=config.networking.networkType
            )

            # Check for network overlaps
            overlap_errors = net_config.validate_no_overlap()
            errors.extend(overlap_errors)

        except Exception as e:
            errors.append(f"Network validation error: {str(e)}")

        return errors

    @staticmethod
    def _validate_baremetal_platform(config: InstallConfig) -> List[str]:
        """Validate baremetal platform configuration."""
        errors = []

        bm = config.platform.baremetal
        if not bm:
            return errors

        # Validate VIPs are provided (unless single master)
        if config.controlPlane.replicas > 1:
            if not bm.apiVIPs or len(bm.apiVIPs) == 0:
                errors.append("API VIP is required for HA deployments")

            if not bm.ingressVIPs or len(bm.ingressVIPs) == 0:
                errors.append("Ingress VIP is required for HA deployments")

        # Validate host configurations
        for i, host in enumerate(bm.hosts):
            # Check BMC address format
            if not host.bmc.address:
                errors.append(f"Host {i} ({host.name}): BMC address is required")

            # Check boot MAC address format
            if not host.bootMACAddress:
                errors.append(f"Host {i} ({host.name}): Boot MAC address is required")

        # Check for duplicate MAC addresses
        mac_addresses = [h.bootMACAddress for h in bm.hosts]
        duplicates = [mac for mac in mac_addresses if mac_addresses.count(mac) > 1]
        if duplicates:
            errors.append(f"Duplicate MAC addresses found: {set(duplicates)}")

        # Check for duplicate host names
        host_names = [h.name for h in bm.hosts]
        duplicates = [name for name in host_names if host_names.count(name) > 1]
        if duplicates:
            errors.append(f"Duplicate host names found: {set(duplicates)}")

        return errors

    @staticmethod
    def get_config_summary(config_dict: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a summary of the configuration."""
        summary = {
            "cluster_name": config_dict.get("metadata", {}).get("name"),
            "base_domain": config_dict.get("baseDomain"),
            "network_type": config_dict.get("networking", {}).get("networkType"),
        }

        # Control plane info
        cp = config_dict.get("controlPlane", {})
        summary["control_plane_replicas"] = cp.get("replicas", 0)

        # Compute info
        compute = config_dict.get("compute", [])
        summary["worker_replicas"] = sum(c.get("replicas", 0) for c in compute)

        # Platform info
        platform = config_dict.get("platform", {})
        if "baremetal" in platform:
            bm = platform["baremetal"]
            summary["platform"] = "baremetal"
            summary["api_vips"] = bm.get("apiVIPs", [])
            summary["ingress_vips"] = bm.get("ingressVIPs", [])
            summary["host_count"] = len(bm.get("hosts", []))
            summary["provisioning_network"] = bm.get("provisioningNetwork", "Disabled")

        return summary
