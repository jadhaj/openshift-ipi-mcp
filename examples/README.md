# IPI Provisioner MCP - Usage Examples

This directory contains example configurations and usage scenarios.

## Example Interactions with the MCP Server

### Example 1: Generate a 3-Node HA Config

```
User: Generate an install-config for:
- Cluster name: prod-ocp
- Base domain: company.com
- 3 masters, 2 workers
- API VIP: 10.10.10.100
- Ingress VIP: 10.10.10.101
- Machine network: 10.10.10.0/24

Hosts:
- master-0: BMC redfish://10.10.10.10, MAC 52:54:00:00:00:01
- master-1: BMC redfish://10.10.10.11, MAC 52:54:00:00:00:02
- master-2: BMC redfish://10.10.10.12, MAC 52:54:00:00:00:03
- worker-0: BMC redfish://10.10.10.13, MAC 52:54:00:00:00:04
- worker-1: BMC redfish://10.10.10.14, MAC 52:54:00:00:00:05
```

### Example 2: Test BMC Connectivity

```
User: Test these BMC connections:
- redfish://10.10.10.10 (admin/password123)
- redfish://10.10.10.11 (admin/password123)
- redfish://10.10.10.12 (admin/password123)
```

### Example 3: Validate Network Configuration

```
User: Check if these networks overlap:
- Cluster: 10.128.0.0/14
- Service: 172.30.0.0/16
- Machine: 192.168.1.0/24
```

### Example 4: Calculate Pod Network Capacity

```
User: How many nodes can I run with cluster CIDR 10.128.0.0/14 and hostPrefix 23?
```

Response: 512 nodes with 510 pod IPs per node

### Example 5: Generate DNS Configuration

```
User: What DNS records do I need for cluster 'ocp' with base domain 'example.com',
API VIP 192.168.1.10, and Ingress VIP 192.168.1.11?
```

Response:
```
Required DNS Records:
- api.ocp.example.com → 192.168.1.10 (A record)
- *.apps.ocp.example.com → 192.168.1.11 (A record)

Validation commands:
- dig api.ocp.example.com +short
- dig test.apps.ocp.example.com +short
```

### Example 6: Complete Installation Workflow

```
User: Help me install a compact 3-node cluster

Step 1: Get template
User: Show me the compact cluster template

Step 2: Customize
User: Generate config for 'lab-cluster' with base domain 'lab.local',
      API VIP 192.168.50.10, Ingress VIP 192.168.50.11
      [provide host details...]

Step 3: Validate
User: Validate this config [paste config]

Step 4: Test BMCs
User: Test BMC connectivity for all hosts

Step 5: Check DNS
User: Generate DNS config for this cluster

Step 6: Extract installer
User: Extract openshift-install from quay.io/openshift-release-dev/ocp-release:4.17.0-x86_64

Step 7: Prepare installation
User: Prepare installation in /home/user/lab-cluster
```

## Tips

1. **Always validate** your config before installation
2. **Test BMC connectivity** before starting installation
3. **Verify DNS** records exist for HA/Compact clusters
4. **Check network overlaps** to avoid configuration issues
5. **Use templates** as a starting point
6. **Monitor installation logs** during the installation process

## Common Network Configurations

### Home Lab (Small)
```
Machine Network: 192.168.1.0/24
Cluster Network: 10.128.0.0/14
Service Network: 172.30.0.0/16
API VIP: 192.168.1.10
Ingress VIP: 192.168.1.11
```

### Enterprise (Medium)
```
Machine Network: 10.10.0.0/16
Cluster Network: 10.128.0.0/14
Service Network: 172.30.0.0/16
API VIP: 10.10.100.10
Ingress VIP: 10.10.100.11
```

### Multi-site (Large)
```
Machine Network: 172.16.0.0/12
Cluster Network: 10.128.0.0/14
Service Network: 172.30.0.0/16
API VIP: 172.16.0.100
Ingress VIP: 172.16.0.101
```
