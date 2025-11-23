"""Baremetal host models."""

from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator, ConfigDict
import re


class BMCConfig(BaseModel):
    """BMC configuration."""
    address: str
    username: str
    password: str
    disable_certificate_verification: bool = Field(default=True)

    @field_validator('address')
    @classmethod
    def validate_bmc_address(cls, v: str) -> str:
        """Validate BMC address format."""
        # Should be a valid URL with redfish://, ipmi://, etc.
        if not v.startswith(('redfish://', 'redfish+http://', 'redfish+https://',
                            'ipmi://', 'idrac-virtualmedia://', 'ilo5-virtualmedia://')):
            raise ValueError(
                f"BMC address must start with a valid protocol "
                f"(redfish://, ipmi://, etc.), got: {v}"
            )
        return v


class BootMACAddress(BaseModel):
    """Boot MAC address configuration."""
    address: str

    @field_validator('address')
    @classmethod
    def validate_mac_address(cls, v: str) -> str:
        """Validate MAC address format."""
        mac_pattern = re.compile(r'^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$')
        if not mac_pattern.match(v):
            raise ValueError(
                f"Invalid MAC address format: {v}. "
                f"Expected format: XX:XX:XX:XX:XX:XX or XX-XX-XX-XX-XX-XX"
            )
        return v.lower()


class RootDeviceHints(BaseModel):
    """Root device hints for host installation."""
    deviceName: Optional[str] = None
    hctl: Optional[str] = None
    model: Optional[str] = None
    vendor: Optional[str] = None
    serialNumber: Optional[str] = None
    minSizeGigabytes: Optional[int] = None
    wwn: Optional[str] = None
    wwnWithExtension: Optional[str] = None
    wwnVendorExtension: Optional[str] = None
    rotational: Optional[bool] = None


class BareMetalHost(BaseModel):
    """Baremetal host specification."""
    name: str
    role: str  # master or worker
    bmc: BMCConfig
    bootMACAddress: str
    hardware_profile: Optional[str] = Field(default=None, alias="hardwareProfile")
    root_device_hints: Optional[RootDeviceHints] = Field(default=None, alias="rootDeviceHints")

    @field_validator('role')
    @classmethod
    def validate_role(cls, v: str) -> str:
        """Validate host role."""
        if v not in ['master', 'worker']:
            raise ValueError(f"Role must be 'master' or 'worker', got: {v}")
        return v

    model_config = ConfigDict(populate_by_name=True)


class BaremetalInventory(BaseModel):
    """Inventory of baremetal hosts."""
    hosts: list[BareMetalHost] = Field(default_factory=list)

    def get_masters(self) -> list[BareMetalHost]:
        """Get all master nodes."""
        return [host for host in self.hosts if host.role == 'master']

    def get_workers(self) -> list[BareMetalHost]:
        """Get all worker nodes."""
        return [host for host in self.hosts if host.role == 'worker']

    def count_by_role(self) -> Dict[str, int]:
        """Count hosts by role."""
        return {
            'master': len(self.get_masters()),
            'worker': len(self.get_workers()),
            'total': len(self.hosts)
        }
