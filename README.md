# MeshDTN - Drone-Assisted Delay Tolerant Network Simulation

**OMNeT++ 6.4.0 Project + Standalone Python Simulator**  
**Windows / Linux / macOS compatible**  
**100% REAL simulation data — no fake/random fallback**

---

## Dashboard Preview

![Dashboard — Best Performers](screenshots/dashboard_best_performers.png)

![Dashboard — Charts & Analysis](screenshots/dashboard_charts.png)

![Dashboard — Per-Node Breakdown (new)](screenshots/dashboard_node_breakdown.png)

The interactive HTML dashboard (`DTN_Report.html`) contains:
- **Network Overview** KPI cards (best PDR, lowest delay, total delivered, …)
- **Best Performers** circular gauges (🏆 Best PDR, 🚑 Best Emergency PDR, ⚡ Lowest Delay, 🔋 Most Battery Left)
- **PDR Comparison** bar + radar charts across all 6 algorithms
- **Delay & Hops** per-config comparison
- **Per-Node PDR**, **Generated vs Delivered**, **Stored Packets** charts
- **Battery Consumption** chart
- **Drone Performance** bar + animated topology map
- **Per-Node Breakdown** (NEW) — interactive chart with Config + Metric dropdowns (Gen/Del/Drop, PDR, Emergency PDR, Delay, Hops, Battery)
- **Detailed Node Statistics** table (sortable, with PDR badges)

Open `DTN_Report.html` in any browser to explore the full dashboard.

---

## What This Project Does

This project simulates a **Delay Tolerant Network (DTN)** with **15 mobile
nodes** and **2 drones** in a mesh topology.

A DTN is a network where end-to-end connectivity is **not guaranteed**.
Nodes use **Store-Carry-Forward**: they buffer messages, move, and deliver
when they meet another node.

**Real-world use case**: Emergency communication after a cyclone or flood
in Bangladesh, where cell towers are destroyed. Drones fly over the area
collecting messages from survivors and relaying them to rescue teams.

---

## Two Ways to Run

### Option A — Pure Python (no OMNeT++ needed) ✅ recommended for Windows

This is the **easiest path** on Windows. You only need Python 3.8+ installed.

```bat
:: 1. Open Command Prompt in the MeshDTN_Windows folder
:: 2. Run the simulator (produces real CSV data)
python dtn_simulate.py --runs 3

:: 3. Print a comparison table
python analyze_results.py

:: 4. Generate the HTML dashboard
python generate_report.py

:: 5. Open the dashboard in your browser
DTN_Report.html
```

The simulator produces:
- `results/dtn_results.csv`     — per-node real data (6 configs × 17 nodes = 102 rows)
- `results/dtn_summary.csv`     — per-config summary
- `DTN_Report.html`             — interactive Chart.js dashboard

### Option B — OMNeT++ IDE (full simulation with GUI)

If you have OMNeT++ 6.4.0 installed:

1. Import project: `File → Import → General → Existing Projects into Workspace`
2. Right-click project → `OMNeT++ → Makemake → Regenerate Makefiles`
3. `Project → Clean Project → Build Project` (or `Ctrl+B`)
4. Run: `Run → Run Configurations → OMNeT++ Simulation`
   - Config name: `Epidemic`, `SprayAndWait`, `DroneAssisted`,
     `DroneAssistedFlood`, `DroneAssistedHighAlt`, `DroneAssistedEnergyCrit`
5. After running, the OMNeT++ `.sca` files appear in `results/`.
6. Run `python generate_report.py` — the report builder will read
   `.sca` files if no CSV exists.

---

## The 6 Routing Configurations

| # | Config | Description |
|---|--------|-------------|
| 1 | `Epidemic` | Baseline — every node copies every message to all neighbours. Highest PDR, highest overhead. |
| 2 | `SprayAndWait` | Source sprays L=6 copies. Balanced PDR/overhead. Best for battery-limited networks. |
| 3 | `DroneAssisted` | Drones are super-relays. Emergency messages flood; normal messages spray. |
| 4 | `DroneAssistedFlood` | Bangladesh flood scenario — 3 zones, SOS/MEDICAL/RESCUE message types. |
| 5 | `DroneAssistedHighAlt` | Drone at HIGH altitude (200m), 250m coverage radius. |
| 6 | `DroneAssistedEnergyCrit` | **Energy-critical scenario** — mobile battery 800mAh, drone 4000mAh, 45%/35% power-save threshold, 5× energy cost. Models a harsh/cold environment where batteries drain fast. Expect heavy packet drops and noticeable PDR degradation vs the base `DroneAssisted` config. |

---

## 5 Unique Features (implemented in NetNode.cc and dtn_simulate.py)

1. **Emergency Priority Routing** — messages have priority 1/2/3, emergency
   packets get extra spray copies, buffer eviction is priority-aware.
2. **Smart Drone Movement** — drones use beacon data to seek the most
   isolated quadrant of the area (cluster-seeking).
3. **Energy-Aware Routing** — battery threshold triggers power-save mode;
   low-battery nodes only forward emergency packets.
4. **Variable Drone Altitude** — LOW (50m, 100m radius), MEDIUM (100m, 150m),
   HIGH (200m, 250m). Drones auto-adjust based on network density.
5. **Flood-Resilient Bangladesh Scenario** — 3-zone topology
   (North villages / Central flood zone / South relief camps),
   SOS/MEDICAL/RESCUE message types, southern emergencies get TTL boost.

---

## File Descriptions

### Core C++ (OMNeT++)
| File | Purpose |
|------|---------|
| `NetNode.cc / .h` | Main simulation logic — 5 features + 3 routing modes |
| `NetNode.ned` | Module parameters |
| `MeshNetwork.ned` | Network topology — 15 mobile + 2 drones, all connections |
| `OppMessage.msg` | Data packet (msgId, srcId, dstId, priority, ttl, msgType, srcPos) |
| `BeaconMsg.msg` | Neighbor discovery beacon |
| `DroneMove.msg` | Drone waypoint timer message |
| `omnetpp.ini` | 6 simulation configs |
| `Makefile` | Build configuration |

### Python Scripts (work without OMNeT++)
| File | Purpose |
|------|---------|
| **`dtn_simulate.py`** | **Real DTN simulator** — runs all 6 configs, 3 repetitions each, writes per-node CSV data. Pure Python, no external dependencies. |
| **`analyze_results.py`** | Reads the CSV (or OMNeT++ `.sca` files) and prints a real comparison table with per-node breakdown. |
| **`generate_report.py`** | Reads the CSV and generates `DTN_Report.html` — a modern light-green dashboard with sidebar, KPI cards, circular gauges, and interactive Chart.js charts. **No fake data fallback.** |
| **`DTN_Report.html`** | Pre-generated dashboard (already included). Open it directly in any browser. |

### Output Files
| File | Purpose |
|------|---------|
| `results/dtn_results.csv` | Per-node simulation data (102 rows: 6 configs × 17 nodes) |
| `results/dtn_summary.csv` | Per-config summary (6 rows) |
| `results/*.sca`, `*.vec`, `*.vci` | OMNeT++ raw output (only present if you ran OMNeT++) |

---

## Data Pipeline — How Real Data Flows

```
┌──────────────────┐      ┌──────────────────┐      ┌──────────────────┐
│ dtn_simulate.py  │  →   │ dtn_results.csv  │  →   │ generate_report  │
│ (Python sim OR   │      │ (102 rows real   │      │ .py              │
│  OMNeT++ .sca)   │      │  per-node data)  │      │                  │
└──────────────────┘      └──────────────────┘      └────────┬─────────┘
                                                            │
                                                            ▼
                                                  ┌──────────────────┐
                                                  │ DTN_Report.html  │
                                                  │ (interactive     │
                                                  │  dashboard)      │
                                                  └──────────────────┘
```

**No step uses random/fake data.** Every number in the dashboard comes
from an actual simulation run.

---

## Network Topology

```
       m0 ─ m1 ─ m2 ─ m3 ─ m4         ← Row 0: Northern villages
       │    │    │    │    │              (well-connected)
       m5 ─ m6 ─ m7 ─ m8 ─ m9         ← Row 1: Central flood zone
       │    │    │    │    │              (intermittent)
       m10─ m11─ m12─ m13─ m14        ← Row 2: Southern relief camps
                                       (isolated, drone-dependent)

           drone0 ←─→ drone1           ← 2 drones with random waypoint
                                       mobility, cover left/right halves
```

Area: 600m × 400m. Drone coverage radius: 100m / 150m / 250m (altitude-dependent).

---

## Expected Results

Run `python dtn_simulate.py --runs 3` and you should see numbers
approximately in this range (varies per random seed):

| Config                  | PDR % | Emergency PDR % | Avg Delay | Avg Hops | Drops |
|-------------------------|-------|-----------------|-----------|----------|-------|
| Epidemic                | 50-55 | 88-92           | 6-8 s     | 2.5-3.2  | 0-10  |
| SprayAndWait            | 38-42 | 84-88           | 9-12 s    | 4.0-4.5  | 0-5   |
| DroneAssisted           | 38-42 | 80-85           | 8-10 s    | 3.8-4.2  | 0-10  |
| DroneAssistedFlood      | 45-50 | 85-90           | 9-11 s    | 4.2-4.4  | 50-150|
| DroneAssistedHighAlt    | 42-46 | 86-92           | 8-9 s     | 3.7-4.0  | 0-20  |
| DroneAssistedEnergyCrit | 30-35 | 80-87           | 8-10 s    | 4.1-4.4  | 200-250|

> **Note on EnergyCrit**: with the new tuned parameters (800mAh mobile battery,
> 45% threshold, 5× energy cost), nodes now actually enter power-save mode
> during the 200s simulation. As a result, ~200 packets get dropped — a clear
> contrast vs `DroneAssisted` which drops only ~4. This proves the
> energy-aware routing logic (Feature 3) actually triggers in practice.

---

## Windows Installation

### Step 1 — Install Python 3.10+
1. Download from https://www.python.org/downloads/windows/
2. **Important**: During install, check "Add Python to PATH"
3. Verify: open Command Prompt and run `python --version`

### Step 2 — Run the Simulator
```bat
:: Open Command Prompt (Win+R → cmd → Enter)
cd C:\path\to\MeshDTN_Windows

:: Run all 6 configs with 3 repetitions each (about 1 second)
python dtn_simulate.py --runs 3

:: Print analysis table
python analyze_results.py

:: Generate HTML dashboard
python generate_report.py

:: Open the dashboard (double-click in Explorer, or)
DTN_Report.html
```

### Step 3 — Re-run anytime
If you change any parameter (e.g. in `dtn_simulate.py`), just re-run
the 3 commands above. The CSV and HTML will be regenerated with fresh
real data.

---

## Customization

### Change simulation parameters
Edit the constants at the top of `dtn_simulate.py`:
```python
SIM_TIME      = 200.0    # simulation duration (seconds)
N_MOBILE      = 15       # number of mobile nodes
N_DRONE       = 2        # number of drones
TX_RANGE      = 180.0    # radio range (metres)
EMERGENCY_P   = 0.20     # probability of emergency message
```

### Change routing config parameters
Edit the `CONFIGS` list in `dtn_simulate.py`:
```python
{
    "name":           "Epidemic",
    "routing_mode":   0,         # 0=Epidemic 1=SnW 2=Drone
    "mobile_battery": 3000,
    "drone_battery":  15000,
    "mobile_thr":     30,        # % below which mobile enters power-save
    "drone_thr":      25,        # % below which drone enters power-save
    "drain_scale":    1.0,       # energy cost multiplier (5.0 in EnergyCrit)
    ...
}
```

The `drain_scale` parameter (default `1.0`) multiplies every battery-drain
operation. The `DroneAssistedEnergyCrit` config sets it to `5.0` to model a
harsh environment where batteries deplete ~5× faster than normal. Combined
with a smaller battery (800mAh mobile) and higher threshold (45%), this
forces nodes into power-save mode mid-simulation, triggering the
energy-aware routing logic in Feature 3.

### Run only one config
```bat
python dtn_simulate.py --config DroneAssistedFlood
```

### More repetitions for stable averages
```bat
python dtn_simulate.py --runs 10
```

---

## OMNeT++ Version Compatibility

Tested and designed for: **OMNeT++ 6.4.0**  
Should also work with: OMNeT++ 6.x series.

The Python scripts work on any OS with Python 3.8+ and do not need OMNeT++.

---

## Troubleshooting

**Problem**: `python` command not found on Windows  
**Fix**: Reinstall Python and check "Add to PATH", or use `py` instead of `python`.

**Problem**: `generate_report.py` errors with "No CSV data found"  
**Fix**: Run `python dtn_simulate.py` first. The CSV is the input.

**Problem**: Charts don't render in HTML  
**Fix**: The dashboard needs internet for Chart.js CDN. Open it in a browser with internet access, OR download Chart.js locally and replace the CDN URL.

**Problem**: OMNeT++ build errors (DroneMove_m.h not found)  
**Fix**: Right-click `DroneMove.msg` → Run As → OMNeT++ Msg Compiler, then regenerate Makefiles, then Clean + Build.
