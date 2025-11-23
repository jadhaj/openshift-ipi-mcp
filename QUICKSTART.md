# Quick Start Guide - IPI Provisioner MCP Server

Get started with the IPI Provisioner MCP Server in 5 minutes!

## Prerequisites

- Python 3.12+
- `uv` package manager
- Claude Desktop or compatible MCP client

## Installation

```bash
cd /Users/jhajyahy/mcp/ipi-provisioner-mcp
uv sync
```

## Configuration

Add to your MCP client configuration (`~/.config/claude-desktop/mcp.json`):

```json
{
  "mcpServers": {
    "ipi-provisioner": {
      "command": "uv",
      "args": ["run", "python", "/Users/jhajyahy/mcp/ipi-provisioner-mcp/main.py"],
      "description": "IPI Cluster Provisioning Assistant"
    }
  }
}
```

Restart your MCP client (Claude Desktop).

## Quick Test

Ask Claude:

```
List available install-config templates
```

You should see:
- baremetal-ipi-compact (3 masters, no workers)
- baremetal-ipi-ha (3 masters, 2+ workers)

## First Install Config

### Option 1: Use a Template

```
Show me the baremetal-ipi-compact template
```

Then customize the values.

### Option 2: Generate from Scratch

```
Generate a Compact install-config with:
- Cluster name: lab-compact
- Base domain: lab.local
- Machine network: 192.168.100.0/24
- API VIP: 192.168.100.10
- Ingress VIP: 192.168.100.11
- Pull secret: {...}
- SSH key: ssh-rsa AAAAB3...
```

## Validate Your Config

```
Validate this install-config:
[paste your config]
```

## Test BMC Connectivity

```
Test BMC connection to redfish://192.168.100.10 with username admin and password changeme
```

## Check Network Configuration

```
Validate network config with:
- Cluster CIDR: 10.128.0.0/14
- Service CIDR: 172.30.0.0/16
- Machine CIDR: 192.168.100.0/24
```

## Extract OpenShift Installer

```
Extract openshift-install from quay.io/openshift-release-dev/ocp-release:4.17.0-x86_64 to /tmp
```

## What's Next?

1. Read the [README](README.md) for complete documentation
2. Check [examples](examples/README.md) for detailed workflows
3. Explore all 24 available MCP tools

## Common Commands

| Task | Command |
|------|---------|
| List templates | `list_config_templates` |
| Get template | `get_config_template("baremetal-ipi-ha")` |
| Validate config | `validate_install_config(yaml_content)` |
| Test BMC | `test_bmc_connection(address, user, pass)` |
| Validate network | `validate_complete_network_config(...)` |
| Generate DNS | `generate_dns_config(...)` |
| Check installer | `check_installer_binary()` |

## Troubleshooting

**Server not responding?**
- Check MCP client logs
- Verify path in mcp.json
- Ensure `uv sync` completed successfully

**Tool not found?**
- Restart MCP client
- Check server logs

**Tests failing?**
```bash
cd /Users/jhajyahy/mcp/ipi-provisioner-mcp
uv run pytest tests/ -v
```

All 13 tests should pass.

## Support

For issues, check:
1. README.md - Complete documentation
2. examples/README.md - Usage examples
3. Test files - See how services work

---

**Happy provisioning!** 🚀
