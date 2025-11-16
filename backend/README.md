# LambdaPump Backend

Backend service for the LambdaPump wastewater pump control and optimization system.

## Features

- **REST API**: FastAPI-based API for pump control and scheduling
- **OPC UA Server**: Industrial automation interface for SCADA integration
- **Pump Scheduler**: Optimization engine for cost-effective pump operation
- **AI-Powered Planning**: LLM-based decision support via Google Gemini
- **Real-time Monitoring**: Track tank levels, flow rates, and energy consumption

## Quick Start

### Installation

```bash
cd backend
uv sync
```

### Configuration

Create a `.env` file:

```bash
# Required for AI features
VERTEX_AI_API_KEY=your_api_key_here

# Optional OPC UA configuration
OPCUA_ENABLED=true
OPCUA_ENDPOINT=opc.tcp://0.0.0.0:4840/lambdapump/server/
OPCUA_NAMESPACE=http://lambdapump.example.org
```

### Running the Server

```bash
# Start the FastAPI server (includes OPC UA server)
uvicorn main:app --host 0.0.0.0 --port 8000

# Or with auto-reload for development
uvicorn main:app --reload
```

The server will start on `http://localhost:8000` with:
- REST API: `http://localhost:8000/docs` (Swagger UI)
- OPC UA Server: `opc.tcp://localhost:4840/lambdapump/server/`

## API Endpoints

### Health Check

```bash
GET /health
```

### Pump Scheduling

```bash
POST /decision24
```

Generate a 24-hour optimized pump schedule using AI.

### OPC UA Integration

```bash
# Get pump state
GET /opcua/pump/{pump_id}

# Control pump
POST /opcua/control
{
  "pump_id": "S1",
  "action": "start"  # or "stop"
}
```

## OPC UA Interface

The backend includes a full OPC UA server for industrial automation integration. See [OPC_UA_README.md](OPC_UA_README.md) for detailed documentation.

### Quick OPC UA Example

```python
from asyncua import Client

async with Client("opc.tcp://localhost:4840/lambdapump/server/") as client:
    nsidx = await client.get_namespace_index("http://lambdapump.example.org")
    
    # Read pump state
    pump_node = client.get_node(f"ns={nsidx};s=PumpSystem.Pump_S1.IsOn")
    is_on = await pump_node.read_value()
    print(f"Pump S1: {'ON' if is_on else 'OFF'}")
```

### OPC UA Features

- ✅ Read/write pump states (8 pumps: S1, S2, L1-L6)
- ✅ Monitor system variables (tank volume, level, inflow)
- ✅ Call methods (StartPump, StopPump, StartAllPumps, StopAllPumps)
- ✅ Subscribe to data changes
- ✅ Standard OPC UA protocol for broad compatibility

## Pump System

### Pump Configuration

- **Small Pumps**: S1, S2 (1500 m³/h, 190 kW)
- **Large Pumps**: L1-L6 (3100 m³/h, 330 kW)

### Optimization Constraints

- Tank capacity: 350 - 133,725 m³
- Minimum runtime: 2 hours (8 × 15-min intervals)
- Minimum downtime: 2 hours
- At least one pump always running
- Drain target: Reach 375 m³ daily (when inflow < 100,000 m³)

### Optimization Methods

1. **MILP (Mixed-Integer Linear Programming)**: Optimal solution using PuLP/CBC
2. **Heuristic**: Fast feasible solution when MILP unavailable or times out

## Project Structure

```
backend/
├── agents/          # AI agents (F1 prediction, etc.)
├── api/             # FastAPI routes and schemas
├── examples/        # Example scripts
│   ├── opcua_client_example.py
│   └── opcua_integration_example.py
├── models/          # Domain models
├── services/        # Business logic
│   ├── decision24_service.py
│   ├── forecast_service.py
│   ├── llm_client.py
│   ├── opcua_server.py          # OPC UA server
│   └── pump_scheduler_service.py
├── tests/           # Unit tests
├── config.py        # Configuration
├── main.py          # FastAPI application
└── pyproject.toml   # Dependencies
```

## Testing

Run all tests:

```bash
pytest
```

Run specific test suites:

```bash
# OPC UA tests
pytest tests/test_opcua_server.py -v

# Pump scheduler tests
pytest tests/test_pump_scheduler_service.py -v

# F1 prediction tests
pytest tests/test_f1_predari.py -v
```

## Development

### Adding New Features

1. **Service Layer**: Add business logic in `services/`
2. **API Layer**: Add endpoints in `api/routes.py` and schemas in `api/schemas.py`
3. **Tests**: Add tests in `tests/`
4. **Documentation**: Update relevant README files

### Code Quality

- Follow existing code style
- Write small, focused functions
- Add docstrings and type hints
- Keep tests comprehensive

### Running with OPC UA Disabled

```bash
OPCUA_ENABLED=false uvicorn main:app
```

## Examples

### Pump Optimization Script

```bash
python examples/opcua_integration_example.py
```

This demonstrates:
- Loading forecast data
- Running optimization
- Updating OPC UA server with results

### OPC UA Client

```bash
python examples/opcua_client_example.py
```

This demonstrates:
- Connecting to OPC UA server
- Reading/writing pump states
- Calling OPC UA methods
- Subscribing to data changes

## Troubleshooting

### OPC UA Server Won't Start

- Check if port 4840 is available: `lsof -i :4840`
- Ensure `asyncua` is installed: `uv sync`
- Check logs for initialization errors

### MILP Solver Issues

The MILP solver (PuLP) is optional. If unavailable, the system automatically falls back to the heuristic scheduler.

To install PuLP:

```bash
uv pip install pulp
```

### API Key Errors

Some features require `VERTEX_AI_API_KEY` in `.env`:

```bash
VERTEX_AI_API_KEY=your_key_here
```

## Performance

- **REST API**: < 50ms typical response time
- **OPC UA**: < 10ms read/write latency
- **Optimization**: 1-60s depending on method (heuristic < 1s, MILP 1-60s)
- **Concurrent Clients**: Supports multiple simultaneous OPC UA connections

## Documentation

- [OPC UA Interface](OPC_UA_README.md) - Detailed OPC UA documentation
- [API Documentation](http://localhost:8000/docs) - Interactive Swagger UI (when server running)
- [OpenAPI Schema](scripts/export_openapi.py) - Export OpenAPI specification

## License

See project root for license information.

