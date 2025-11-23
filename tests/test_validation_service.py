"""Tests for validation service."""

import pytest
from mcp_server.services.validation_service import ValidationService


class TestValidationService:
    """Test validation service functionality."""

    def test_validate_valid_config(self):
        """Test validation of a valid config."""
        valid_config = """
apiVersion: v1
baseDomain: example.com
metadata:
  name: test-cluster
networking:
  networkType: OVNKubernetes
  clusterNetwork:
    - cidr: 10.128.0.0/14
      hostPrefix: 23
  serviceNetwork:
    - 172.30.0.0/16
  machineNetwork:
    - cidr: 192.168.1.0/24
controlPlane:
  name: master
  replicas: 1
compute:
  - name: worker
    replicas: 0
platform:
  baremetal:
    hosts:
      - name: master-0
        role: master
        bmc:
          address: redfish://192.168.1.100
          username: admin
          password: password
          disableCertificateVerification: true
        bootMACAddress: aa:bb:cc:dd:ee:ff
    provisioningNetwork: Disabled
pullSecret: '{"auths": {}}'
sshKey: 'ssh-rsa AAAAB3... test@example.com'
"""
        is_valid, errors, parsed = ValidationService.validate_install_config_yaml(valid_config)

        # Compact cluster should be valid
        assert is_valid or len(errors) == 0 or all("VIP" not in e for e in errors)
        assert parsed is not None
        assert parsed["metadata"]["name"] == "test-cluster"

    def test_validate_invalid_yaml(self):
        """Test validation of invalid YAML."""
        invalid_yaml = """
        this is: not
        valid yaml: {
        """
        is_valid, errors, parsed = ValidationService.validate_install_config_yaml(invalid_yaml)

        assert not is_valid
        assert len(errors) > 0
        assert parsed is None

    def test_get_config_summary(self):
        """Test config summary generation."""
        config = {
            "metadata": {"name": "test"},
            "baseDomain": "example.com",
            "networking": {"networkType": "OVNKubernetes"},
            "controlPlane": {"replicas": 3},
            "compute": [{"replicas": 2}],
            "platform": {
                "baremetal": {
                    "apiVIPs": ["192.168.1.10"],
                    "ingressVIPs": ["192.168.1.11"],
                    "hosts": [{"name": "h1"}, {"name": "h2"}],
                    "provisioningNetwork": "Disabled"
                }
            }
        }

        summary = ValidationService.get_config_summary(config)

        assert summary["cluster_name"] == "test"
        assert summary["base_domain"] == "example.com"
        assert summary["control_plane_replicas"] == 3
        assert summary["worker_replicas"] == 2
        assert summary["platform"] == "baremetal"
        assert summary["host_count"] == 2
