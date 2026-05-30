# MeshDTN — Drone-Assisted Delay Tolerant Network Simulation
## OMNeT++ 6.4.0 Project | Complete Guide

---

## What This Project Does

This is an **OMNeT++ simulation** of a **Delay Tolerant Network (DTN)**
with 15 mobile nodes and 2 drones in a mesh topology, modelled after a
real **Bangladesh flood scenario** in the Chittagong region.

A DTN is a network where **end-to-end connectivity is NOT guaranteed**.
Nodes use **Store-Carry-Forward**: they buffer messages, move, and
deliver when they meet another node.

**Real-world use case**: Emergency communication after a cyclone or flood
in Bangladesh, where cell towers are destroyed. Drones fly over the area
collecting messages from survivors and relaying them to rescue teams.

---

## Three Routing Algorithms

### 1. Epidemic Routing
- Every node copies every message to ALL neighbours
- Highest PDR (Packet Delivery Ratio)
- Highest overhead (network flooding)
- Best for: small networks, disaster zones

### 2. Spray-and-Wait
- Source sprays L=6 copies into the network
- Each relay gives floor(L/2) copies to one neighbour
- When copies=1 → WAIT for direct delivery
- Balanced PDR and overhead
- Best for: battery-limited networks

### 3. Drone-Assisted DTN
- **Drones move adaptively** — 70% cluster-seeking + 30% random
- Drones fly across the 600×400m area collecting & redistributing msgs
- Emergency messages always flood-forward (priority=3)
- Mobile nodes spray to nearby nodes; drones broadcast to all
- Best for: large sparse networks with infrastructure damage

---

## 5 Unique Features

This project goes beyond standard DTN simulation with five unique,
real-world-inspired features:

### 1. Emergency Priority Routing
- **3-tier priority system**: LOW, NORMAL, EMERGENCY
- **3 emergency message types**: SOS (distress), MEDICAL (health data),
  RESCUE (coordination)
- Emergency messages are **always flood-forwarded**, regardless of
  the active routing protocol
- Priority-based buffer eviction: low-priority messages dropped first
- Emergency generation rates are higher in flood zone and relief camps

### 2. Adaptive Drone Movement
- Drones spend **70% of movement** heading toward the quadrant with
  fewest known neighbours (cluster-seeking)
- **30% random exploration** for coverage diversity
- Based on real-time beacon data from neighbouring nodes
- Far more effective than pure random waypoint in sparse,
  disaster-affected networks

### 3. Energy-Aware Routing
- Every node tracks its own battery level
- **30% battery threshold** triggers power-save mode
- In power-save: only emergency messages are forwarded
- Drones descend to LOW altitude when battery is low
- Preserves critical energy for life-saving message delivery

### 4. Variable Drone Altitude
- **3 altitude levels** with different coverage and energy trade-offs:
  - LOW (50m) → 100m coverage radius, low battery drain
  - MEDIUM (100m) → 150m coverage radius, medium drain
  - HIGH (200m) → 250m coverage radius, high drain
- Altitude auto-adjusts based on network density
- Sparse areas → fly higher for coverage; dense areas → descend to save energy

### 5. Flood-Resilient Bangladesh Scenario
- **3 geographic zones** mapped to real coordinates in Chittagong region:
  - **Northern Villages** — Higher ground, stable connectivity
  - **Central Flood Zone** — Severely disrupted, infrastructure damaged
  - **Southern Relief Camps** — Isolated coastal areas, drone-dependent
- Emergency message rates are higher in flood and relief zones
- Visualised on **real OpenStreetMap** of the Chittagong region
- Reflects the reality of annual Bangladesh flood disasters

---

## Network Topology

- **15 mobile nodes** (m0–m14) in a 5×3 grid with horizontal, vertical,
  and diagonal cross-links
- **2 drones** (drone0, drone1) with adaptive mobility
- **drone0** covers the **left half**: m0–m2, m5–m7, m10–m11
- **drone1** covers the **right half**: m2–m4, m7–m9, m12–m14
- Nodes **m2** and **m7** are in the **overlap zone** (connected to both drones)
- Drones are connected to each other for relay
- **3 flood zones**: Northern villages, Central flood zone, Southern relief camps

---

## Project Files

```
MeshDTN/
├── NetNode.cc              ← Main simulation logic (3 algorithms + 5 features)
├── NetNode.h               ← C++ class definition (battery, altitude, scenario)
├── NetNode.ned             ← Module parameters (batteryThreshold, droneAltitude, etc.)
├── MeshNetwork.ned         ← Network topology (15 nodes + 2 drones)
├── OppMessage.msg          ← Data packet (msgType: LOW/NORMAL/EMERGENCY, position)
├── BeaconMsg.msg           ← Neighbour discovery beacon (position, isDrone, battery)
├── DroneMove.msg           ← Drone waypoint timer (altitude field)
├── OppMessage_m.h / _m.cc  ← Auto-generated from OppMessage.msg
├── BeaconMsg_m.h / _m.cc   ← Auto-generated from BeaconMsg.msg
├── DroneMove_m.h / _m.cc   ← Auto-generated from DroneMove.msg
├── package.ned             ← Package declaration (meshdtn)
├── omnetpp.ini             ← 6 simulation configurations
├── Makefile                ← Build configuration (all .msg files included)
├── .project                ← Eclipse/OMNeT++ IDE project descriptor
├── .oppbuildspec           ← OMNeT++ build specification
├── dtn_simulate.py         ← Standalone Python DTN simulator
├── analyze_results.py      ← OMNeT++ .sca result analysis script
├── generate_report.py      ← HTML report generator (Chart.js)
├── dashboard.html          ← Interactive dashboard (gradient UI + real Bangladesh map)
├── DTN_Report.html         ← Full simulation report (gradient UI + real map)
├── MeshDTN_Proposal.tex    ← LaTeX academic proposal (IIUC format, Overleaf-ready)
└── README.md               ← This file
```

---

## Setup in OMNeT++ IDE

### Step 1 — Import Project
```
File → Import → General → Existing Projects into Workspace
→ Browse to MeshDTN folder
→ Finish
```

### Step 2 — Build (IMPORTANT: Follow exactly)
```
1. Right-click project → OMNeT++ → Makemake → Regenerate Makefiles
2. Project → Clean Project
3. Project → Build Project   (or Ctrl+B)
```

**Why Step 1 is needed:** DroneMove.msg was added later to the project.
OMNeT++ IDE does NOT auto-detect new .msg files. You MUST regenerate
the Makefile first, otherwise DroneMove_m.h and DroneMove_m.cc will
NOT be generated, and you will get compile errors.

If you still get "file not found" errors after the above steps, try:
```
Right-click DroneMove.msg  → Run As → OMNeT++ Msg Compiler
Right-click OppMessage.msg → Run As → OMNeT++ Msg Compiler
Right-click BeaconMsg.msg  → Run As → OMNeT++ Msg Compiler
Then: Right-click project → OMNeT++ → Makemake → Regenerate Makefiles
Then: Project → Clean Project → Build Project
```

### Step 3 — Run Simulation

**Method A: GUI (Qtenv)**
```
Run → Run Configurations → OMNeT++ Simulation
Config name: Epidemic / SprayAndWait / DroneAssisted / etc.
→ Run
```
Watch the drones move in the network view!

**Method B: Command line (all 6 configs)**
```bash
./MeshDTN -m -u Cmdenv -c Epidemic              -r 0
./MeshDTN -m -u Cmdenv -c SprayAndWait           -r 0
./MeshDTN -m -u Cmdenv -c DroneAssisted          -r 0
./MeshDTN -m -u Cmdenv -c DroneAssistedFlood     -r 0
./MeshDTN -m -u Cmdenv -c DroneAssistedHighAlt   -r 0
./MeshDTN -m -u Cmdenv -c DroneAssistedEnergyCrit -r 0
```

### Step 4 — Analyse Results
```bash
python3 analyze_results.py results/
```
This prints a comparison table of PDR, delay, hops across all configs.

### Step 5 — View Dashboard
Open `dashboard.html` in any web browser. Click **Load Demo Data** to
see pre-loaded results with all charts and the real Bangladesh map.
Or upload your own `dtn_results.csv` from the simulation.

### Step 6 — Python Standalone Simulator
```bash
python3 dtn_simulate.py
```
Runs all 3 routing algorithms without OMNeT++ — pure Python.

---

## Simulation Configurations

| Config Name                  | Routing         | Special Settings                      |
|------------------------------|-----------------|---------------------------------------|
| Epidemic                     | Epidemic        | Standard epidemic flooding            |
| SprayAndWait                 | Spray-and-Wait  | L=6 copies per message                |
| DroneAssisted                | Drone-Assisted  | Drone relay + partial spray           |
| DroneAssistedFlood           | Drone-Assisted  | Bangladesh flood scenario zones       |
| DroneAssistedHighAlt         | Drone-Assisted  | Drones at HIGH altitude (200m)        |
| DroneAssistedEnergyCrit      | Drone-Assisted  | Low battery threshold (20%)           |

---

## Expected Results

| Config        | PDR%    | Avg Delay | Avg Hops | Notes                  |
|---------------|---------|-----------|----------|------------------------|
| Epidemic      | ~55-75% | ~1-4s     | ~0.5-2   | High overhead          |
| SprayAndWait  | ~25-50% | ~6-18s    | ~1-2.5   | Lower overhead         |
| DroneAssisted | ~50-78% | ~1-8s     | ~0.3-1.2 | Best with mobility     |

*Results vary per run (random seed). Run repeat=3 for averages.*

**Emergency PDR** is significantly higher than overall PDR across all
Drone-Assisted configurations, demonstrating the effectiveness of
priority-based routing.

---

## Key Concepts

**Store-Carry-Forward**: Buffer → Move → Deliver when contact found

**PDR (Packet Delivery Ratio)**: Global = totalDelivered / totalGenerated × 100%
(calculated across the entire network, not per-node)

**Emergency PDR**: Delivered emergency messages / Generated emergency messages × 100%
Critical metric for disaster communication evaluation

**Adaptive Drone Mobility**: 70% cluster-seeking + 30% random exploration.
Drones navigate toward quadrants with fewest known neighbours using
beacon data, then explore randomly for coverage diversity.

**Variable Altitude**: LOW (50m, 100m radius), MEDIUM (100m, 150m radius),
HIGH (200m, 250m radius). Higher altitude = better coverage but faster
battery drain.

**Energy-Aware Mode**: When battery drops below threshold (default 30%),
node enters power-save — forwards only emergency messages. Drones
descend to LOW altitude to conserve remaining energy.

**Buffer Eviction**: When buffer full, lowest-priority oldest message
is dropped first. Emergency messages (priority=3) survive longest.

**TTL (Time-to-Live)**: Messages expire after 150-250 sim-seconds.

**Flood Zones**: Northern Villages (stable), Central Flood Zone (disrupted),
Southern Relief Camps (isolated, drone-dependent). Mapped to real
Chittagong region coordinates on OpenStreetMap.

---

## HTML Dashboard Features

- **Gradient UI design** with light background and colourful cards
- **Real Bangladesh map** (Chittagong region) using OpenStreetMap + Leaflet.js
- **3 flood zones** shown as coloured overlays on the map
- **Drone coverage circles** and flight paths visualised
- **9 interactive charts** via Chart.js: PDR, delay, hops, battery,
  emergency vs normal PDR, drone performance, per-node PDR,
  message flow, altitude vs coverage
- **KPI cards** for quick overview of key metrics
- **Full statistics table** with all node data
- **Demo mode** with realistic pre-loaded simulation data
- **CSV upload** for real OMNeT++ simulation results
- **PNG export** for all charts

---

## OMNeT++ Version Compatibility
Tested and designed for: **OMNeT++ 6.4.0** (Windows MinGW/Clang + Linux)
Should also work with: OMNeT++ 6.x series

---

## Authors
- Umme Benin Yeasmin Meem (C231452)
- Kazi Namira Meyheg Sanam (C231450)

**Supervisor**: Nourin Noushrat Noushin, Lecturer, Dept of CSE, IIUC

**Course**: CSE-3634 — Computer Networks Lab, Semester 7th, Section 7BF, Group B

**Institution**: International Islamic University Chittagong, Bangladesh
