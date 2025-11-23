"""Service for BMC operations and validation."""

import httpx
import asyncio
from typing import Dict, Any, Tuple
from ..config import BMC_TIMEOUT


class BMCService:
    """Service for BMC connectivity and validation."""

    @staticmethod
    async def test_redfish_connection(
        address: str,
        username: str,
        password: str,
        verify_ssl: bool = False
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Test Redfish BMC connectivity.

        Args:
            address: BMC address (e.g., redfish://192.168.1.100)
            username: BMC username
            password: BMC password
            verify_ssl: Whether to verify SSL certificates

        Returns:
            Tuple of (success, message, details)
        """
        details = {}

        try:
            # Parse address to get HTTP URL
            http_url = address.replace("redfish://", "https://")
            http_url = address.replace("redfish+https://", "https://")
            http_url = address.replace("redfish+http://", "http://")

            # Test /redfish/v1 endpoint
            redfish_url = f"{http_url}/redfish/v1"

            async with httpx.AsyncClient(
                verify=verify_ssl,
                timeout=BMC_TIMEOUT,
                auth=(username, password)
            ) as client:
                # First try without auth to see if endpoint exists
                try:
                    response = await client.get(redfish_url)
                    details["status_code"] = response.status_code
                    details["endpoint"] = redfish_url

                    if response.status_code == 200:
                        data = response.json()
                        details["redfish_version"] = data.get("RedfishVersion")
                        details["service_id"] = data.get("Id")
                        details["manufacturer"] = data.get("Oem", {}).get("Manufacturer")

                        return True, "Redfish connection successful", details

                    elif response.status_code == 401:
                        # Try with authentication
                        auth_response = await client.get(
                            redfish_url,
                            auth=(username, password)
                        )
                        details["status_code"] = auth_response.status_code

                        if auth_response.status_code == 200:
                            data = auth_response.json()
                            details["redfish_version"] = data.get("RedfishVersion")
                            return True, "Redfish connection successful (with auth)", details
                        else:
                            return False, f"Authentication failed: {auth_response.status_code}", details

                    else:
                        return False, f"Unexpected status code: {response.status_code}", details

                except httpx.TimeoutException:
                    return False, f"Connection timeout after {BMC_TIMEOUT}s", details
                except httpx.ConnectError as e:
                    return False, f"Connection error: {str(e)}", details

        except Exception as e:
            return False, f"Error testing Redfish connection: {str(e)}", details

    @staticmethod
    async def test_ipmi_connection(
        address: str,
        username: str,
        password: str
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Test IPMI BMC connectivity (requires ipmitool).

        Note: This is a placeholder. Actual implementation would require
        executing ipmitool commands.

        Args:
            address: BMC address (e.g., ipmi://192.168.1.100)
            username: BMC username
            password: BMC password

        Returns:
            Tuple of (success, message, details)
        """
        details = {"note": "IPMI testing requires ipmitool to be installed"}

        # Extract IP from address
        ip_address = address.replace("ipmi://", "")

        details["address"] = ip_address
        details["recommendation"] = (
            f"To test IPMI manually, run: "
            f"ipmitool -I lanplus -H {ip_address} -U {username} -P '***' power status"
        )

        return (
            False,
            "IPMI testing not implemented (requires ipmitool). Use Redfish if possible.",
            details
        )

    @staticmethod
    async def validate_bmc_config(
        bmc_type: str,
        address: str,
        username: str,
        password: str,
        verify_ssl: bool = False
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Validate BMC configuration.

        Args:
            bmc_type: Type of BMC (redfish, ipmi, etc.)
            address: BMC address
            username: BMC username
            password: BMC password
            verify_ssl: Whether to verify SSL certificates

        Returns:
            Tuple of (success, message, details)
        """
        if bmc_type.startswith("redfish"):
            return await BMCService.test_redfish_connection(
                address, username, password, verify_ssl
            )
        elif bmc_type == "ipmi":
            return await BMCService.test_ipmi_connection(
                address, username, password
            )
        else:
            return (
                False,
                f"Unsupported BMC type: {bmc_type}",
                {"supported_types": ["redfish", "redfish-virtualmedia", "ipmi"]}
            )

    @staticmethod
    def parse_bmc_address(address: str) -> Dict[str, str]:
        """
        Parse BMC address to extract components.

        Args:
            address: BMC address (e.g., redfish://192.168.1.100)

        Returns:
            Dictionary with protocol, host, port
        """
        parts = address.split("://", 1)
        if len(parts) != 2:
            return {"error": "Invalid BMC address format"}

        protocol = parts[0]
        rest = parts[1]

        # Check for port
        if ":" in rest:
            host, port = rest.rsplit(":", 1)
        else:
            host = rest
            port = "443" if protocol.startswith("redfish") else "623"

        return {
            "protocol": protocol,
            "host": host,
            "port": port,
            "full_address": address
        }

    @staticmethod
    def generate_bmc_test_script(
        hosts: list[Dict[str, Any]]
    ) -> str:
        """
        Generate a bash script to test BMC connectivity for multiple hosts.

        Args:
            hosts: List of host configurations with BMC details

        Returns:
            Bash script as string
        """
        script_lines = [
            "#!/bin/bash",
            "# BMC Connectivity Test Script",
            "# Generated by IPI Provisioner MCP",
            "",
            "echo 'Testing BMC connectivity for all hosts...'",
            "echo '==========================================='",
            ""
        ]

        for i, host in enumerate(hosts, 1):
            name = host.get("name", f"host-{i}")
            bmc = host.get("bmc", {})
            address = bmc.get("address", "")

            if address.startswith("redfish"):
                http_url = address.replace("redfish://", "https://")
                http_url = http_url.replace("redfish+https://", "https://")
                http_url = http_url.replace("redfish+http://", "http://")

                script_lines.extend([
                    f"echo 'Testing {name} ({http_url})'",
                    f"curl -k -s -o /dev/null -w '%{{http_code}}' {http_url}/redfish/v1",
                    "echo ''",
                    ""
                ])

        return "\n".join(script_lines)
