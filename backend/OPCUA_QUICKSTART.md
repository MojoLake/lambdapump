# OPC UA Quick Start Guide

## Starting the OPC UA Server

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000
```

The OPC UA server automatically starts at: `opc.tcp://localhost:4840/lambdapump/server/`

## Connecting with UaExpert (GUI)

1. Download [UaExpert](https://www.unified-automation.com/products/development-tools/uaexpert.html)
2. Click **Server** → **Add** → **Custom Discovery**
3. Enter URL: `opc.tcp://localhost:4840/lambdapump/server/`
4. Right-click server → **Connect**
5. Browse the address space in the left panel
6. Drag variables to the middle panel to monitor them

## Python Client (Quick)

```python
import asyncio
from asyncua import Client

async def main():
    async with Client("opc.tcp://localhost:4840/lambdapump/server/") as client:
        # Get namespace
        ns = await client.get_namespace_index("http://lambdapump.example.org")
        
        # Read tank volume
        node = client.get_node(f"ns={ns};s=PumpSystem.TankVolume_m3")
        volume = await node.read_value()
        print(f"Tank: {volume} m³")
        
        # Control pump
        pump = client.get_node(f"ns={ns};s=PumpSystem.Pump_S1.IsOn")
        await pump.write_value(True)  # Start pump
        print("Pump S1 started")

asyncio.run(main())
```

## REST API (Alternative)

```bash
# Get pump state
curl http://localhost:8000/opcua/pump/S1

# Start pump
curl -X POST http://localhost:8000/opcua/control \
  -H "Content-Type: application/json" \
  -d '{"pump_id":"S1", "action":"start"}'
```

## Address Space Overview

```
Objects/PumpSystem/
  ├── TankVolume_m3         (Double)
  ├── TankLevel_m           (Double)
  ├── InflowRate_m3ph       (Double)
  ├── TotalPumped_m3        (Double)
  ├── Pump_S1/
  │   ├── IsOn              (Boolean)
  │   ├── FlowRate_m3ph     (Double)
  │   ├── PowerConsumption_kW (Double)
  │   └── Status            (String)
  ├── Pump_S2/...
  ├── Pump_L1/...
  ├── Pump_L2/...
  ├── Pump_L3/...
  ├── Pump_L4/...
  ├── Pump_L5/...
  ├── Pump_L6/...
  └── Methods/
      ├── StartPump(pump_id: String)
      ├── StopPump(pump_id: String)
      ├── StartAllPumps()
      └── StopAllPumps()
```

## Common Tasks

### Read All Pump States

```python
pump_ids = ["S1", "S2", "L1", "L2", "L3", "L4", "L5", "L6"]
for pump_id in pump_ids:
    node = client.get_node(f"ns={ns};s=PumpSystem.Pump_{pump_id}.IsOn")
    is_on = await node.read_value()
    print(f"{pump_id}: {'ON' if is_on else 'OFF'}")
```

### Subscribe to Changes

```python
class Handler:
    def datachange_notification(self, node, val, data):
        print(f"Changed: {val}")

handler = Handler()
sub = await client.create_subscription(100, handler)
node = client.get_node(f"ns={ns};s=PumpSystem.Pump_S1.IsOn")
await sub.subscribe_data_change(node)
```

### Call Methods

```python
pump_system = client.get_node(f"ns={ns};i=1")
start_method = await pump_system.get_child([f"{ns}:StartPump"])
result = await pump_system.call_method(start_method, "L1")
print(result)
```

## Environment Variables

```bash
# Disable OPC UA
export OPCUA_ENABLED=false

# Change endpoint
export OPCUA_ENDPOINT=opc.tcp://0.0.0.0:4841/custom/

# Change namespace
export OPCUA_NAMESPACE=http://custom.example.org
```

## Pump Specifications

| Pump | Type  | Flow Rate | Power | Count |
|------|-------|-----------|-------|-------|
| S1   | Small | 1500 m³/h | 190 kW| 1     |
| S2   | Small | 1500 m³/h | 190 kW| 1     |
| L1-L6| Large | 3100 m³/h | 330 kW| 6     |

## Troubleshooting

**Cannot connect**: Check server is running (`lsof -i :4840`)

**Port in use**: Change port via `OPCUA_ENDPOINT` environment variable

**Namespace not found**: Verify namespace URL matches server configuration

## Next Steps

- See [OPC_UA_README.md](OPC_UA_README.md) for detailed documentation
- Run examples: `python examples/opcua_client_example.py`
- View REST API: `http://localhost:8000/docs`

