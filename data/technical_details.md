# Optimizing Wastewater Pumping

## Challenge for Junction 2025

**Organized by HSY (Helsingin seudun ympäristöpalvelut)**

---

## Task

Design a pump control scheme that minimizes energy costs while fulfilling certain boundary conditions.

---

## System Description

### Overview

- Wastewater is pumped from a collection tunnel to the head of the wastewater treatment plant (WWTP)
- There are **6 big and 2 small pumps**
- Cost of pumping is determined by energy consumption and price of electricity

### Energy Requirements

Energy requirement is determined by:

- Pumped flowrate
- Difference in elevation H (L2 – L1, m)
- Pump efficiency η, %

### System Parameters

- **L2** (WWTP level, pump pressure side): **constant at 30 m**
- **L1** (tunnel level, pump suction side): determined by:
  - **F1**: Inflow from sewer network
  - **F2**: Flow pumped to the WWTP

### System Diagram

```
F1 → [Tunnel with L1] → [Pumps 1.1-1.4, 2.1-2.4] → F2 → [WWTP at L2]
         V (volume)
```

---

## Data

### Provided Dataset (14 days, dt = 15 min)

- Inflow to tunnel **F1**
- Suction level **L1**
- Volume of water in tunnel **V**
- Pumped flow per pump
- Power intake per pump
- Drive frequency per pump
- Electricity price as two alternative time series

### Other Data

- Formula for calculating V as function of L1
- Pump curves showing dependency of pumped flow, H and η

---

## Boundary Conditions

### Physical Constraints

- Pump capacities (see pump curves and data)
- **Min and max limits for L1:**
  - L1min: **0 m**
  - L1max: **8 m**
- **L2: 30 m**

### Operational Constraints

- Pumped flow to WWTP (F2) should be **as close to constant as possible, with smooth changes**
- **Pumping must not be stopped entirely**
- **Pumps must not start and stop frequently (<2h)**
- **Pumps to be operated at or close to full speed (>47.5 Hz)**
- **Good pump efficiency is desirable**
- **Tunnel must be emptied (L1 < 0.5 m) once every day during low inflow**
  - Not necessary during rain events (high inflow)

---

## Phenomena & Dynamics

- **Large tunnel volume** = delay between pump activation and impact
- **Seasonality, daily usage cycle:** morning & evening peaks, low night consumption
- **Storm rain effect:** rapid, episodic increase in inflow

---

## Technical Setup & Limitations

- **Dataset:** 14 days
- **Data format:** CSV / Excel
- **Simulation:** Offline Python-based model
- **Optional:** Feedforward control or multi-agent AI-based logic
- **Visualization:** Cross-sectional view with topography, tanks, and pumps

---

## Targeted Outcome

- Data-driven, intelligent pump control algorithm
- Accounts for delay, demand peaks, rainfall, and electricity price
- Accounting for pump efficiency is a plus
- Allows scenario testing in a simulation environment

---

## Further Development Potential

- Generic solution applicable to other wastewater plants e.g.:
  - Viikinmäki (HSY)
  - Sulkavuori (Tampereen keskuspuhdistamo)
  - Kakola (Turun vesi)
  - Others in Finland / globally
- Potential for productization through collaboration
- Possible integration with OPC UA/Digital Twin architecture
