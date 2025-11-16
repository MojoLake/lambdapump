# OPC UA Interface for Pump Control

This document describes the OPC UA interface for the LambdaPump pump control system.

## Overview

The OPC UA (Open Platform Communications Unified Architecture) interface provides industrial-standard communication for monitoring and controlling wastewater pumps. This enables integration with SCADA systems, PLCs, and other industrial automation equipment.

## Features

- **Real-time pump monitoring**: Read pump states, flow rates, power consumption
- **Remote pump control**: Start/stop individual pumps or all pumps
- **System-level monitoring**: Track tank volume, water level, inflow rates
- **Industrial standard protocol**: Full OPC UA compliance for broad compatibility
- **RESTful API wrapper**: HTTP endpoints for easy integration with web applications

## Architecture

### Components

1. **OPC UA Server** (`services/opcua_server.py`)
   - Runs as async background task alongside FastAPI
   - Exposes pump data through OPC UA address space
   - Provides read/write access to pump variables
   - Includes callable methods for pump control

2. **REST API Endpoints** (`api/routes.py`)
   - `/opcua/pump/{pump_id}` - Get pump state
   - `/opcua/control` - Control pump (start/stop)

3. **Configuration** (`config.py`)
   - `OPCUA_ENABLED` - Enable/disable OPC UA server
   - `OPCUA_ENDPOINT` - Server endpoint URL
   - `OPCUA_NAMESPACE` - Custom namespace URI

## Configuration

### Environment Variables

```bash
# Enable/disable OPC UA server (default: true)
OPCUA_ENABLED=true

# OPC UA server endpoint (default: opc.tcp://0.0.0.0:4840/lambdapump/server/)
OPCUA_ENDPOINT=opc.tcp://0.0.0.0:4840/lambdapump/server/

# OPC UA namespace (default: http://lambdapump.example.org)
OPCUA_NAMESPACE=http://lambdapump.example.org
```

### Starting the Server

The OPC UA server starts automatically when the FastAPI application starts (if enabled):

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000
```

To disable OPC UA:

```bash
OPCUA_ENABLED=false uvicorn main:app
```

## OPC UA Address Space

### System Node Structure

```
Objects/
└── PumpSystem/
    ├── TankVolume_m3 (Double, read/write)
    ├── TankLevel_m (Double, read/write)
    ├── InflowRate_m3ph (Double, read/write)
    ├── TotalPumped_m3 (Double, read/write)
    ├── Pump_S1/
    │   ├── IsOn (Boolean, read/write)
    │   ├── Frequency_Hz (Double, read/write)
    │   ├── FlowRate_m3ph (Double, read/write)
    │   ├── PowerConsumption_kW (Double, read/write)
    │   ├── RuntimeHours (Double, read/write)
    │   └── Status (String, read/write)
    ├── Pump_S2/
    │   └── ... (same structure as S1)
    ├── Pump_L1/
    │   └── ... (same structure)
    ├── Pump_L2/
    ├── Pump_L3/
    ├── Pump_L4/
    ├── Pump_L5/
    ├── Pump_L6/
    └── Methods/
        ├── StartPump(pump_id: String) -> String
        ├── StopPump(pump_id: String) -> String
        ├── StartAllPumps() -> String
        └── StopAllPumps() -> String
```

### Pump Identifiers

- **Small Pumps**: `S1`, `S2` (1500 m³/h each, 190 kW)
- **Large Pumps**: `L1`, `L2`, `L3`, `L4`, `L5`, `L6` (3100 m³/h each, 330 kW)

## Usage Examples

### Python OPC UA Client

Using the `asyncua` library:

```python
import asyncio
from asyncua import Client

async def main():
    client = Client("opc.tcp://localhost:4840/lambdapump/server/")
    
    async with client:
        # Get namespace index
        nsidx = await client.get_namespace_index("http://lambdapump.example.org")
        
        # Read pump state
        pump_node = client.get_node(f"ns={nsidx};s=PumpSystem.Pump_S1.IsOn")
        is_on = await pump_node.read_value()
        print(f"Pump S1 is {'ON' if is_on else 'OFF'}")
        
        # Read flow rate
        flow_node = client.get_node(f"ns={nsidx};s=PumpSystem.Pump_S1.FlowRate_m3ph")
        flow = await flow_node.read_value()
        print(f"Flow rate: {flow} m³/h")
        
        # Write pump state (start pump)
        await pump_node.write_value(True)
        print("Pump S1 started")
        
        # Call method to stop pump
        pump_system = client.get_node(f"ns={nsidx};s=PumpSystem")
        result = await pump_system.call_method(f"{nsidx}:StopPump", "S1")
        print(result)

asyncio.run(main())
```

### REST API (HTTP)

Get pump state:

```bash
curl http://localhost:8000/opcua/pump/S1
```

Response:
```json
{
  "pump_id": "S1",
  "is_on": true,
  "frequency": 50.0,
  "flow_rate": 1500.0,
  "power_consumption": 190.0,
  "runtime_hours": 123.5,
  "status": "Running"
}
```

Control pump:

```bash
curl -X POST http://localhost:8000/opcua/control \
  -H "Content-Type: application/json" \
  -d '{"pump_id": "L1", "action": "start"}'
```

Response:
```json
{
  "success": true,
  "message": "Pump L1 started successfully",
  "pump_id": "L1"
}
```

### UaExpert (GUI Client)

1. Download and install [UaExpert](https://www.unified-automation.com/products/development-tools/uaexpert.html)
2. Add server: `opc.tcp://localhost:4840/lambdapump/server/`
3. Connect and browse the address space
4. Drag variables to the data access view for monitoring
5. Right-click on writable variables to change values
6. Browse to Methods and execute pump control functions

## Integration with Pump Scheduler

The OPC UA server can be updated with schedule results:

```python
from services.opcua_server import get_opcua_server
from services.pump_scheduler_service import optimize_pump_schedule

# Run optimization
result = optimize_pump_schedule(inflow, price, level_from_volume)

# Update OPC UA server with current state
server = await get_opcua_server()

for pump_id, states in result["pump_states"].items():
    is_on = bool(states[current_interval])
    flow_rate = 1500.0 if pump_id in ["S1", "S2"] else 3100.0
    power = 190.0 if pump_id in ["S1", "S2"] else 330.0
    
    await server.update_pump_state(
        pump_id,
        is_on=is_on,
        flow_rate=flow_rate if is_on else 0.0,
        power_consumption=power if is_on else 0.0,
    )

# Update system state
await server.update_system_state(
    tank_volume=result["volumes"][current_interval],
    tank_level=result["levels"][current_interval],
    total_pumped=result["total_pumped"],
)
```

## Security Considerations

The current implementation runs without authentication for development purposes.

**For production deployments**, consider:

1. **Enable authentication**: Configure username/password or certificate-based auth
2. **Use encrypted endpoints**: `opc.tcp://...` vs `opc.https://...`
3. **Firewall rules**: Restrict access to port 4840
4. **Network segmentation**: Isolate OPC UA traffic on industrial network
5. **Access control**: Implement role-based permissions in OPC UA

Example with authentication (not yet implemented):

```python
server.set_security_policy([
    ua.SecurityPolicyType.Basic256Sha256_SignAndEncrypt
])
server.load_certificate("server_cert.pem")
server.load_private_key("server_key.pem")
```

## Testing

Run OPC UA tests:

```bash
cd backend
pytest tests/test_opcua_server.py -v
pytest tests/test_opcua_endpoints.py -v
```

## Troubleshooting

### Server won't start

- Check if port 4840 is available: `netstat -an | grep 4840`
- Verify asyncua is installed: `pip show asyncua`
- Check logs for initialization errors

### Cannot connect from client

- Ensure firewall allows port 4840
- Verify endpoint URL matches server configuration
- Check that OPCUA_ENABLED=true

### Pump state not updating

- Verify the pump_id matches exactly (case-sensitive)
- Check that the OPC UA server is running
- Look for errors in server logs

## Performance

- **Refresh rate**: OPC UA variables can be polled at client-defined intervals
- **Simultaneous clients**: Server supports multiple concurrent connections
- **Latency**: Typical read/write operations complete in < 10ms locally

## Future Enhancements

- [ ] Add authentication and encryption
- [ ] Implement alarms and events for pump faults
- [ ] Add historical data access (HA profile)
- [ ] Create companion specification for wastewater pumps
- [ ] Add aggregated metrics (total flow, energy consumption)
- [ ] Implement pump scheduling via OPC UA methods

## References

- [OPC UA Specification](https://opcfoundation.org/developer-tools/specifications-unified-architecture)
- [asyncua Documentation](https://github.com/FreeOpcUa/opcua-asyncio)
- [Python OPC UA Examples](https://github.com/FreeOpcUa/python-opcua/tree/master/examples)

