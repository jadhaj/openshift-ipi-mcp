"""Install config data models."""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


class Metadata(BaseModel):
    """Cluster metadata."""
    name: str


class MachineNetwork(BaseModel):
    """Machine network configuration."""
    cidr: str


class ClusterNetwork(BaseModel):
    """Cluster network configuration."""
    cidr: str
    hostPrefix: int = Field(alias="hostPrefix")


class ServiceNetwork(BaseModel):
    """Service network configuration."""
    cidr: str = Field(default="172.30.0.0/16")


class Networking(BaseModel):
    """Networking configuration."""
    networkType: str = Field(default="OVNKubernetes")
    clusterNetwork: List[ClusterNetwork] = Field(default_factory=list)
    serviceNetwork: List[str] = Field(default_factory=list)
    machineNetwork: List[MachineNetwork] = Field(default_factory=list)


class BMCConfig(BaseModel):
    """BMC configuration for baremetal hosts."""
    address: str
    username: str
    password: str
    disableCertificateVerification: bool = Field(default=True)


class BareMetalHostSpec(BaseModel):
    """Baremetal host specification."""
    name: str
    role: str  # master or worker
    bmc: BMCConfig
    bootMACAddress: str
    hardwareProfile: Optional[str] = None
    rootDeviceHints: Optional[Dict[str, Any]] = None


class BaremetalPlatform(BaseModel):
    """Baremetal platform configuration."""
    apiVIPs: List[str] = Field(default_factory=list)
    ingressVIPs: List[str] = Field(default_factory=list)
    hosts: List[BareMetalHostSpec] = Field(default_factory=list)
    provisioningNetwork: str = Field(default="Disabled")
    provisioningNetworkCIDR: Optional[str] = None
    provisioningNetworkInterface: Optional[str] = None
    clusterProvisioningIP: Optional[str] = None
    bootstrapProvisioningIP: Optional[str] = None
    externalBridge: Optional[str] = None
    libvirtURI: Optional[str] = None


class ControlPlane(BaseModel):
    """Control plane configuration."""
    name: str = Field(default="master")
    replicas: int = Field(default=3)
    platform: Optional[Dict[str, Any]] = None


class Compute(BaseModel):
    """Compute configuration."""
    name: str = Field(default="worker")
    replicas: int = Field(default=0)
    platform: Optional[Dict[str, Any]] = None


class Platform(BaseModel):
    """Platform configuration."""
    baremetal: Optional[BaremetalPlatform] = None
    none: Optional[Dict[str, Any]] = None


class ProxyConfig(BaseModel):
    """Proxy configuration."""
    httpProxy: Optional[str] = None
    httpsProxy: Optional[str] = None
    noProxy: Optional[str] = None


class InstallConfig(BaseModel):
    """OpenShift install-config.yaml model."""
    apiVersion: str = Field(default="v1")
    baseDomain: str
    metadata: Metadata
    networking: Networking
    controlPlane: ControlPlane
    compute: List[Compute]
    platform: Platform
    pullSecret: str
    sshKey: str
    proxy: Optional[ProxyConfig] = None
    additionalTrustBundle: Optional[str] = None
    imageContentSources: Optional[List[Dict[str, Any]]] = None

    model_config = ConfigDict(populate_by_name=True)
