"""Network configuration models."""

from typing import Optional, List
from pydantic import BaseModel, Field, field_validator
import ipaddress


class MachineNetwork(BaseModel):
    """Machine network configuration."""
    cidr: str

    @field_validator('cidr')
    @classmethod
    def validate_cidr(cls, v: str) -> str:
        """Validate CIDR notation."""
        try:
            ipaddress.ip_network(v, strict=False)
        except ValueError as e:
            raise ValueError(f"Invalid CIDR format: {v}. Error: {e}")
        return v


class ClusterNetwork(BaseModel):
    """Cluster (pod) network configuration."""
    cidr: str
    hostPrefix: int = Field(ge=1, le=32)

    @field_validator('cidr')
    @classmethod
    def validate_cidr(cls, v: str) -> str:
        """Validate CIDR notation."""
        try:
            network = ipaddress.ip_network(v, strict=False)
            # Cluster network should typically be large enough
            if network.prefixlen > 16:
                raise ValueError(
                    f"Cluster network CIDR prefix too large: /{network.prefixlen}. "
                    f"Recommended: /14 or larger network"
                )
        except ValueError as e:
            raise ValueError(f"Invalid CIDR format: {v}. Error: {e}")
        return v


class ServiceNetwork(BaseModel):
    """Service network configuration."""
    cidr: str

    @field_validator('cidr')
    @classmethod
    def validate_cidr(cls, v: str) -> str:
        """Validate CIDR notation."""
        try:
            ipaddress.ip_network(v, strict=False)
        except ValueError as e:
            raise ValueError(f"Invalid CIDR format: {v}. Error: {e}")
        return v


class VIPConfig(BaseModel):
    """Virtual IP configuration."""
    api_vip: str
    ingress_vip: str

    @field_validator('api_vip', 'ingress_vip')
    @classmethod
    def validate_ip(cls, v: str) -> str:
        """Validate IP address."""
        try:
            ipaddress.ip_address(v)
        except ValueError as e:
            raise ValueError(f"Invalid IP address: {v}. Error: {e}")
        return v


class DNSConfig(BaseModel):
    """DNS configuration requirements."""
    base_domain: str
    cluster_name: str
    api_vip: str
    ingress_vip: str

    def get_required_records(self) -> dict[str, str]:
        """Get required DNS records."""
        return {
            f"api.{self.cluster_name}.{self.base_domain}": self.api_vip,
            f"*.apps.{self.cluster_name}.{self.base_domain}": self.ingress_vip,
        }


class NetworkConfig(BaseModel):
    """Complete network configuration."""
    cluster_networks: List[ClusterNetwork] = Field(default_factory=list)
    service_networks: List[ServiceNetwork] = Field(default_factory=list)
    machine_networks: List[MachineNetwork] = Field(default_factory=list)
    vips: Optional[VIPConfig] = None
    network_type: str = Field(default="OVNKubernetes")

    @field_validator('network_type')
    @classmethod
    def validate_network_type(cls, v: str) -> str:
        """Validate network type."""
        valid_types = ["OVNKubernetes", "OpenShiftSDN"]
        if v not in valid_types:
            raise ValueError(
                f"Invalid network type: {v}. Must be one of: {', '.join(valid_types)}"
            )
        return v

    def validate_no_overlap(self) -> List[str]:
        """Validate that networks don't overlap."""
        errors = []
        networks = []

        # Collect all networks
        for cluster_net in self.cluster_networks:
            networks.append(("Cluster", ipaddress.ip_network(cluster_net.cidr)))

        for service_net in self.service_networks:
            networks.append(("Service", ipaddress.ip_network(service_net.cidr)))

        for machine_net in self.machine_networks:
            networks.append(("Machine", ipaddress.ip_network(machine_net.cidr)))

        # Check for overlaps
        for i, (name1, net1) in enumerate(networks):
            for name2, net2 in networks[i+1:]:
                if net1.overlaps(net2):
                    errors.append(
                        f"{name1} network {net1} overlaps with {name2} network {net2}"
                    )

        return errors
