"""Tests for network service."""

import pytest
from mcp_server.services.network_service import NetworkService


class TestNetworkService:
    """Test network service functionality."""

    def test_validate_cidr_format_valid(self):
        """Test CIDR validation with valid input."""
        is_valid, msg = NetworkService.validate_cidr_format("192.168.1.0/24")
        assert is_valid
        assert "Valid" in msg

    def test_validate_cidr_format_invalid(self):
        """Test CIDR validation with invalid input."""
        is_valid, msg = NetworkService.validate_cidr_format("not-a-cidr")
        assert not is_valid

    def test_validate_ip_in_network_true(self):
        """Test IP in network check - positive case."""
        is_in, msg = NetworkService.validate_ip_in_network("192.168.1.10", "192.168.1.0/24")
        assert is_in
        assert "is in network" in msg

    def test_validate_ip_in_network_false(self):
        """Test IP in network check - negative case."""
        is_in, msg = NetworkService.validate_ip_in_network("10.0.0.1", "192.168.1.0/24")
        assert not is_in
        assert "NOT in network" in msg

    def test_check_network_overlap_true(self):
        """Test network overlap check - overlapping networks."""
        overlaps, msg = NetworkService.check_network_overlap(
            "192.168.1.0/24", "192.168.1.0/28"
        )
        assert overlaps
        assert "overlap" in msg.lower()

    def test_check_network_overlap_false(self):
        """Test network overlap check - non-overlapping networks."""
        overlaps, msg = NetworkService.check_network_overlap(
            "192.168.1.0/24", "10.0.0.0/8"
        )
        assert not overlaps
        assert "No overlap" in msg

    def test_validate_vip_config_valid(self):
        """Test VIP validation with valid config."""
        errors = NetworkService.validate_vip_config(
            "192.168.1.10", "192.168.1.11", "192.168.1.0/24"
        )
        assert len(errors) == 0

    def test_validate_vip_config_same_vips(self):
        """Test VIP validation with same VIPs."""
        errors = NetworkService.validate_vip_config(
            "192.168.1.10", "192.168.1.10", "192.168.1.0/24"
        )
        assert len(errors) > 0
        assert any("must be different" in e for e in errors)

    def test_validate_vip_config_out_of_network(self):
        """Test VIP validation with VIP outside network."""
        errors = NetworkService.validate_vip_config(
            "10.0.0.10", "192.168.1.11", "192.168.1.0/24"
        )
        assert len(errors) > 0

    def test_calculate_network_capacity(self):
        """Test network capacity calculation."""
        capacity = NetworkService.calculate_network_capacity("10.128.0.0/14", 23)

        assert "max_nodes" in capacity
        assert "ips_per_node" in capacity
        assert capacity["max_nodes"] == 512  # 2^(23-14) = 512
        assert capacity["ips_per_node"] == 510  # 2^(32-23) - 2 = 510
