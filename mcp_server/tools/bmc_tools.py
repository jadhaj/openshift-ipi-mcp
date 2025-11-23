"""MCP tools for BMC configuration and testing."""

from fastmcp import FastMCP
from typing import Dict, Any, List
from ..services.bmc_service import BMCService


def register_bmc_tools(mcp: FastMCP):
    """Register BMC-related MCP tools."""

    @mcp.tool()
    async def test_bmc_connection(
        bmc_address: str,
        username: str,
        password: str,
        verify_ssl: bool = False
    ) -> Dict[str, Any]:
        """
        Test BMC connectivity (Redfish).

        Args:
            bmc_address: BMC address (e.g., 'redfish://192.168.1.100' or 'redfish+https://192.168.1.100')
            username: BMC username
            password: BMC password
            verify_ssl: Whether to verify SSL certificates (default: False)

        Returns:
            Connection test results
        """
        bmc_type = bmc_address.split("://")[0] if "://" in bmc_address else "unknown"

        success, message, details = await BMCService.validate_bmc_config(
            bmc_type=bmc_type,
            address=bmc_address,
            username=username,
            password=password,
            verify_ssl=verify_ssl
        )

        return {
            "success": success,
            "message": message,
            "details": details,
            "bmc_address": bmc_address
        }

    @mcp.tool()
    async def validate_bmc_addresses(
        hosts: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Validate BMC addresses for multiple hosts.

        Args:
            hosts: List of host configurations with BMC details
                   Each host should have: name, bmc.address, bmc.username, bmc.password

        Returns:
            Validation results for all hosts
        """
        results = []
        summary = {
            "total": len(hosts),
            "reachable": 0,
            "unreachable": 0,
            "errors": 0
        }

        for host in hosts:
            name = host.get("name", "unknown")
            bmc = host.get("bmc", {})

            if not bmc:
                results.append({
                    "host": name,
                    "success": False,
                    "error": "No BMC configuration provided"
                })
                summary["errors"] += 1
                continue

            address = bmc.get("address")
            username = bmc.get("username")
            password = bmc.get("password")

            if not all([address, username, password]):
                results.append({
                    "host": name,
                    "success": False,
                    "error": "Incomplete BMC configuration"
                })
                summary["errors"] += 1
                continue

            bmc_type = address.split("://")[0] if "://" in address else "unknown"

            success, message, details = await BMCService.validate_bmc_config(
                bmc_type=bmc_type,
                address=address,
                username=username,
                password=password,
                verify_ssl=False
            )

            results.append({
                "host": name,
                "success": success,
                "message": message,
                "details": details
            })

            if success:
                summary["reachable"] += 1
            else:
                summary["unreachable"] += 1

        return {
            "summary": summary,
            "results": results
        }

    @mcp.tool()
    async def parse_bmc_address(bmc_address: str) -> Dict[str, Any]:
        """
        Parse and validate BMC address format.

        Args:
            bmc_address: BMC address (e.g., 'redfish://192.168.1.100:443')

        Returns:
            Parsed BMC address components
        """
        parsed = BMCService.parse_bmc_address(bmc_address)

        if "error" in parsed:
            return {
                "valid": False,
                "error": parsed["error"],
                "expected_format": "protocol://host[:port] (e.g., redfish://192.168.1.100 or ipmi://192.168.1.100)"
            }

        return {
            "valid": True,
            "parsed": parsed,
            "examples": {
                "redfish": "redfish://192.168.1.100 or redfish+https://192.168.1.100:443",
                "ipmi": "ipmi://192.168.1.100"
            }
        }

    @mcp.tool()
    async def generate_bmc_test_script(
        hosts: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Generate a bash script to test BMC connectivity for multiple hosts.

        Args:
            hosts: List of host configurations with BMC details

        Returns:
            Bash script for testing BMC connectivity
        """
        script = BMCService.generate_bmc_test_script(hosts)

        return {
            "script": script,
            "host_count": len(hosts),
            "usage": "Save this script to a file (e.g., test-bmc.sh), make it executable (chmod +x test-bmc.sh), and run it"
        }
