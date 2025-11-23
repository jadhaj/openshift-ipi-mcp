"""Service for network validation and configuration."""

import ipaddress
from typing import List, Dict, Any, Tuple
from ..models.network import NetworkConfig, VIPConfig, DNSConfig


class NetworkService:
    """Service for network validation and configuration."""

    @staticmethod
    def validate_cidr_format(cidr: str) -> Tuple[bool, str]:
        """
        Validate CIDR notation.

        Args:
            cidr: CIDR string (e.g., "192.168.1.0/24")

        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            network = ipaddress.ip_network(cidr, strict=False)
            return True, f"Valid network: {network}"
        except ValueError as e:
            return False, str(e)

    @staticmethod
    def validate_ip_in_network(ip: str, cidr: str) -> Tuple[bool, str]:
        """
        Validate that an IP address is within a CIDR range.

        Args:
            ip: IP address
            cidr: CIDR range

        Returns:
            Tuple of (is_valid, message)
        """
        try:
            ip_addr = ipaddress.ip_address(ip)
            network = ipaddress.ip_network(cidr, strict=False)

            if ip_addr in network:
                return True, f"{ip} is in network {network}"
            else:
                return False, f"{ip} is NOT in network {network}"

        except ValueError as e:
            return False, f"Validation error: {str(e)}"

    @staticmethod
    def check_network_overlap(cidr1: str, cidr2: str) -> Tuple[bool, str]:
        """
        Check if two networks overlap.

        Args:
            cidr1: First CIDR
            cidr2: Second CIDR

        Returns:
            Tuple of (overlaps, message)
        """
        try:
            net1 = ipaddress.ip_network(cidr1, strict=False)
            net2 = ipaddress.ip_network(cidr2, strict=False)

            if net1.overlaps(net2):
                return True, f"Networks overlap: {net1} and {net2}"
            else:
                return False, f"No overlap: {net1} and {net2}"

        except ValueError as e:
            return False, f"Error: {str(e)}"

    @staticmethod
    def validate_vip_config(
        api_vip: str,
        ingress_vip: str,
        machine_cidr: str
    ) -> List[str]:
        """
        Validate VIP configuration.

        Args:
            api_vip: API VIP address
            ingress_vip: Ingress VIP address
            machine_cidr: Machine network CIDR

        Returns:
            List of error messages (empty if valid)
        """
        errors = []

        # Validate API VIP
        is_valid, msg = NetworkService.validate_ip_in_network(api_vip, machine_cidr)
        if not is_valid:
            errors.append(f"API VIP: {msg}")

        # Validate Ingress VIP
        is_valid, msg = NetworkService.validate_ip_in_network(ingress_vip, machine_cidr)
        if not is_valid:
            errors.append(f"Ingress VIP: {msg}")

        # Check VIPs are different
        if api_vip == ingress_vip:
            errors.append("API VIP and Ingress VIP must be different")

        return errors

    @staticmethod
    def _generate_ptr_record(ip: str) -> str:
        """
        Generate PTR record name from IP address.

        Args:
            ip: IP address (e.g., "10.1.235.25")

        Returns:
            PTR record name (e.g., "25.235.1.10.in-addr.arpa")
        """
        octets = ip.split('.')
        reversed_octets = '.'.join(reversed(octets))
        return f"{reversed_octets}.in-addr.arpa"

    @staticmethod
    def validate_dns_config(
        cluster_name: str,
        base_domain: str,
        api_vip: str,
        ingress_vip: str,
        hosts: List[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Validate and generate DNS configuration.

        Args:
            cluster_name: Cluster name
            base_domain: Base domain
            api_vip: API VIP
            ingress_vip: Ingress VIP
            hosts: Optional list of hosts with 'name' and 'ip' keys

        Returns:
            Dictionary with DNS records and validation info
        """
        dns_config = DNSConfig(
            base_domain=base_domain,
            cluster_name=cluster_name,
            api_vip=api_vip,
            ingress_vip=ingress_vip
        )

        required_records = dns_config.get_required_records()

        # Build DNS entries list
        dns_entries = [
            {
                "record": f"api.{cluster_name}.{base_domain}",
                "type": "A",
                "value": api_vip,
                "description": "API endpoint"
            },
            {
                "record": NetworkService._generate_ptr_record(api_vip),
                "type": "PTR",
                "value": f"api.{cluster_name}.{base_domain}",
                "description": "API VIP reverse lookup"
            },
            {
                "record": f"*.apps.{cluster_name}.{base_domain}",
                "type": "A",
                "value": ingress_vip,
                "description": "Wildcard for application routes"
            }
        ]

        # Add host A and PTR records if provided
        if hosts:
            for host in hosts:
                host_name = host.get('name')
                host_ip = host.get('ip')

                if host_name and host_ip:
                    # A record for host
                    dns_entries.append({
                        "record": f"{host_name}.{base_domain}",
                        "type": "A",
                        "value": host_ip,
                        "description": f"Host {host_name}"
                    })

                    # PTR record for host
                    dns_entries.append({
                        "record": NetworkService._generate_ptr_record(host_ip),
                        "type": "PTR",
                        "value": f"{host_name}.{base_domain}",
                        "description": f"Host {host_name} reverse lookup"
                    })

        # Build validation commands
        validation_commands = [
            f"dig api.{cluster_name}.{base_domain} +short",
            f"dig -x {api_vip} +short",
            f"dig test.apps.{cluster_name}.{base_domain} +short"
        ]

        # Add host validation commands
        if hosts:
            for host in hosts:
                host_name = host.get('name')
                host_ip = host.get('ip')
                if host_name and host_ip:
                    validation_commands.append(f"dig {host_name}.{base_domain} +short")
                    validation_commands.append(f"dig -x {host_ip} +short")

        return {
            "required_records": required_records,
            "dns_entries": dns_entries,
            "validation_commands": validation_commands
        }

    @staticmethod
    def calculate_network_capacity(cidr: str, host_prefix: int) -> Dict[str, Any]:
        """
        Calculate network capacity for cluster network.

        Args:
            cidr: Cluster network CIDR
            host_prefix: Host prefix (subnet size per node)

        Returns:
            Dictionary with capacity calculations
        """
        try:
            network = ipaddress.ip_network(cidr, strict=False)

            # Calculate how many subnets we can have
            network_prefix = network.prefixlen
            subnets_available = 2 ** (host_prefix - network_prefix)

            # Calculate IPs per subnet (minus network and broadcast)
            ips_per_subnet = 2 ** (32 - host_prefix) - 2

            return {
                "network": str(network),
                "network_prefix": network_prefix,
                "host_prefix": host_prefix,
                "max_nodes": subnets_available,
                "ips_per_node": ips_per_subnet,
                "total_ips": int(network.num_addresses),
                "recommendation": (
                    f"This configuration supports up to {subnets_available} nodes, "
                    f"with {ips_per_subnet} pod IPs per node."
                )
            }

        except ValueError as e:
            return {"error": str(e)}

    @staticmethod
    def generate_network_diagram(
        cluster_cidr: str,
        service_cidr: str,
        machine_cidr: str,
        api_vip: str,
        ingress_vip: str
    ) -> str:
        """
        Generate a text-based network diagram.

        Args:
            cluster_cidr: Cluster (pod) network
            service_cidr: Service network
            machine_cidr: Machine network
            api_vip: API VIP
            ingress_vip: Ingress VIP

        Returns:
            Network diagram as string
        """
        diagram = f"""
Network Configuration Diagram
==============================

Machine Network (Physical):
  CIDR: {machine_cidr}
  ├── API VIP: {api_vip}
  ├── Ingress VIP: {ingress_vip}
  └── Baremetal Hosts

Cluster Network (Pods):
  CIDR: {cluster_cidr}
  └── Pod-to-pod communication

Service Network:
  CIDR: {service_cidr}
  └── Kubernetes services (ClusterIP)

Network Flow:
  External → Ingress VIP → Router Pods → Service → Application Pods
  External → API VIP → API Server
"""
        return diagram.strip()
