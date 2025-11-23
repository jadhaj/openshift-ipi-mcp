"""MCP tools for network validation and configuration."""

from fastmcp import FastMCP
from typing import Dict, Any, Optional
from ..services.network_service import NetworkService


def register_network_tools(mcp: FastMCP):
    """Register network-related MCP tools."""

    @mcp.tool()
    async def validate_network_cidr(cidr: str) -> Dict[str, Any]:
        """
        Validate CIDR notation.

        Args:
            cidr: CIDR string (e.g., '192.168.1.0/24')

        Returns:
            Validation result
        """
        is_valid, message = NetworkService.validate_cidr_format(cidr)

        return {
            "valid": is_valid,
            "message": message,
            "cidr": cidr
        }

    @mcp.tool()
    async def check_ip_in_network(ip_address: str, cidr: str) -> Dict[str, Any]:
        """
        Check if an IP address is within a CIDR range.

        Args:
            ip_address: IP address to check
            cidr: CIDR range

        Returns:
            Check result
        """
        is_in_network, message = NetworkService.validate_ip_in_network(ip_address, cidr)

        return {
            "in_network": is_in_network,
            "message": message,
            "ip": ip_address,
            "cidr": cidr
        }

    @mcp.tool()
    async def check_network_overlap(cidr1: str, cidr2: str) -> Dict[str, Any]:
        """
        Check if two networks overlap.

        Args:
            cidr1: First CIDR
            cidr2: Second CIDR

        Returns:
            Overlap check result
        """
        overlaps, message = NetworkService.check_network_overlap(cidr1, cidr2)

        return {
            "overlaps": overlaps,
            "message": message,
            "cidr1": cidr1,
            "cidr2": cidr2
        }

    @mcp.tool()
    async def validate_vip_configuration(
        api_vip: str,
        ingress_vip: str,
        machine_network_cidr: str
    ) -> Dict[str, Any]:
        """
        Validate VIP (Virtual IP) configuration.

        Args:
            api_vip: API VIP address
            ingress_vip: Ingress VIP address
            machine_network_cidr: Machine network CIDR

        Returns:
            Validation results
        """
        errors = NetworkService.validate_vip_config(
            api_vip, ingress_vip, machine_network_cidr
        )

        is_valid = len(errors) == 0

        return {
            "valid": is_valid,
            "errors": errors if errors else [],
            "message": "VIP configuration is valid" if is_valid else f"Found {len(errors)} error(s)",
            "api_vip": api_vip,
            "ingress_vip": ingress_vip,
            "machine_network": machine_network_cidr
        }

    @mcp.tool()
    async def generate_dns_config(
        cluster_name: str,
        base_domain: str,
        api_vip: str,
        ingress_vip: str,
        hosts: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate DNS configuration for the cluster.

        Args:
            cluster_name: Cluster name
            base_domain: Base domain
            api_vip: API VIP address
            ingress_vip: Ingress VIP address
            hosts: Optional JSON string of hosts list. Each host should have 'name' and 'ip' keys.
                   Example: '[{"name": "master-0", "ip": "10.1.235.25"}, {"name": "master-1", "ip": "10.1.235.26"}]'

        Returns:
            Required DNS records and validation commands including A and PTR records for hosts
        """
        import json

        # Parse hosts JSON if provided
        hosts_list = None
        if hosts:
            try:
                hosts_list = json.loads(hosts)
            except json.JSONDecodeError:
                return {
                    "error": "Invalid JSON format for hosts parameter",
                    "example": '[{"name": "master-0", "ip": "10.1.235.25"}]'
                }

        dns_config = NetworkService.validate_dns_config(
            cluster_name, base_domain, api_vip, ingress_vip, hosts_list
        )

        return dns_config

    @mcp.tool()
    async def calculate_cluster_network_capacity(
        cluster_cidr: str,
        host_prefix: int
    ) -> Dict[str, Any]:
        """
        Calculate cluster network capacity.

        Args:
            cluster_cidr: Cluster network CIDR (e.g., '10.128.0.0/14')
            host_prefix: Host prefix - subnet size per node (e.g., 23)

        Returns:
            Capacity calculations (max nodes, IPs per node, etc.)
        """
        capacity = NetworkService.calculate_network_capacity(cluster_cidr, host_prefix)

        return capacity

    @mcp.tool()
    async def generate_network_diagram(
        cluster_cidr: str,
        service_cidr: str,
        machine_cidr: str,
        api_vip: str,
        ingress_vip: str
    ) -> Dict[str, Any]:
        """
        Generate a network diagram for the cluster.

        Args:
            cluster_cidr: Cluster (pod) network CIDR
            service_cidr: Service network CIDR
            machine_cidr: Machine network CIDR
            api_vip: API VIP
            ingress_vip: Ingress VIP

        Returns:
            Network diagram
        """
        diagram = NetworkService.generate_network_diagram(
            cluster_cidr, service_cidr, machine_cidr, api_vip, ingress_vip
        )

        return {
            "diagram": diagram,
            "cluster_network": cluster_cidr,
            "service_network": service_cidr,
            "machine_network": machine_cidr,
            "api_vip": api_vip,
            "ingress_vip": ingress_vip
        }

    @mcp.tool()
    async def validate_complete_network_config(
        cluster_cidr: str,
        service_cidr: str,
        machine_cidr: str,
        api_vip: Optional[str] = None,
        ingress_vip: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Validate complete network configuration for overlaps and validity.

        Args:
            cluster_cidr: Cluster network CIDR
            service_cidr: Service network CIDR
            machine_cidr: Machine network CIDR
            api_vip: Optional API VIP (required for HA)
            ingress_vip: Optional Ingress VIP (required for HA)

        Returns:
            Comprehensive validation results
        """
        errors = []
        warnings = []

        # Validate each CIDR
        for cidr_name, cidr in [
            ("Cluster", cluster_cidr),
            ("Service", service_cidr),
            ("Machine", machine_cidr)
        ]:
            is_valid, msg = NetworkService.validate_cidr_format(cidr)
            if not is_valid:
                errors.append(f"{cidr_name} network: {msg}")

        # Check for overlaps
        network_pairs = [
            ("Cluster", cluster_cidr, "Service", service_cidr),
            ("Cluster", cluster_cidr, "Machine", machine_cidr),
            ("Service", service_cidr, "Machine", machine_cidr),
        ]

        for name1, cidr1, name2, cidr2 in network_pairs:
            overlaps, msg = NetworkService.check_network_overlap(cidr1, cidr2)
            if overlaps:
                errors.append(msg)

        # Validate VIPs if provided
        if api_vip and ingress_vip:
            vip_errors = NetworkService.validate_vip_config(
                api_vip, ingress_vip, machine_cidr
            )
            errors.extend(vip_errors)
        elif api_vip or ingress_vip:
            warnings.append("Both API VIP and Ingress VIP should be provided for HA deployments")

        is_valid = len(errors) == 0

        return {
            "valid": is_valid,
            "errors": errors,
            "warnings": warnings,
            "message": "Network configuration is valid" if is_valid else f"Found {len(errors)} error(s)",
            "networks": {
                "cluster": cluster_cidr,
                "service": service_cidr,
                "machine": machine_cidr
            }
        }
