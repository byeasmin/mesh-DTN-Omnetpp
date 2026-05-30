# MeshDTN — Drone-Assisted Delay Tolerant Network Simulation
## OMNeT++ 6.4.0 Project | Complete Guide

---

## What This Project Does

This is an **OMNeT++ simulation** of a **Delay Tolerant Network (DTN)**
with 15 mobile nodes and 2 drones in a mesh topology.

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
- **Drones move dynamically** using Random Waypoint Mobility Model
- Drones fly across the 600×400m area collecting & redistributing msgs
- Emergency messages always flood (priority=3)
- Mobile nodes spray to nearby nodes; drones broadcast to all
- Best for: large sparse networks with infrastructure damage

---

## Network Topology

- **15 mobile nodes** (m0–m14) in a 5×3 grid with horizontal, vertical,
  and diagonal cross-links
- **2 drones** (drone0, drone1) with Random Waypoint mobility
- **drone0** covers the **left half**: m0–m2, m5–m7, m10–m11
- **drone1** covers the **right half**: m2–m4, m7–m9, m12–m14
- Nodes **m2** and **m7** are in the **overlap zone** (connected to both drones)
- Drones are connected to each other for relay

---

## Project Files

```
MeshDTN/
├── NetNode.cc          ← Main simulation logic (all 3 algorithms)
├── NetNode.h           ← C++ class definition
├── NetNode.ned         ← Module parameters (nodeId, isDrone, totalNodes, etc.)
├── MeshNetwork.ned     ← Network topology (15 nodes + 2 drones)
├── OppMessage.msg      ← Data packet definition (10 fields)
├── BeaconMsg.msg       ← Neighbour discovery beacon
├── DroneMove.msg       ← Drone waypoint timer message
├── DroneMove_m.h       ← Auto-generated from DroneMove.msg
├── DroneMove_m.cc      ← Auto-generated from DroneMove.msg
├── package.ned         ← Package declaration (meshdtn)
├── omnetpp.ini         ← Simulation configurations (3 configs)
├── Makefile            ← Build configuration (includes DroneMove.msg)
├── .project            ← Eclipse/OMNeT++ IDE project descriptor
├── .oppbuildspec       ← OMNeT++ build specification
├── dtn_simulate.py     ← Standalone Python DTN simulator
├── analyze_results.py  ← OMNeT++ .sca result analysis script
├── generate_report.py  ← HTML report generator (Chart.js)
├── dashboard.html      ← Interactive Chart.js dashboard
├── DTN_Report.html     ← Pre-generated static report
└── README.md           ← This file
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
Config name: Epidemic   (or SprayAndWait, or DroneAssisted)
→ Run
```
Watch the drones move in the network view!

**Method B: Command line (all 3 configs)**
```bash
./MeshDTN -m -u Cmdenv -c Epidemic      -r 0
./MeshDTN -m -u Cmdenv -c SprayAndWait  -r 0
./MeshDTN -m -u Cmdenv -c DroneAssisted -r 0
```

### Step 4 — Analyse Results
```bash
python3 analyze_results.py results/
```
This prints a comparison table of PDR, delay, hops across all configs.

### Step 5 — Python Standalone Simulator
```bash
python3 dtn_simulate.py
```
Runs all 3 routing algorithms without OMNeT++ — pure Python.

---

## Expected Results

| Config        | PDR%   | Avg Delay | Avg Hops | Notes                  |
|---------------|--------|-----------|----------|------------------------|
| Epidemic      | ~60-75% | ~0.3s    | ~3-4     | High overhead          |
| SprayAndWait  | ~45-60% | ~0.5s    | ~4-6     | Lower overhead         |
| DroneAssisted | ~65-80% | ~0.4s    | ~4-5     | Best with mobility     |

*Results vary per run (random seed). Run repeat=3 for averages.*

---

## Key Concepts

**Store-Carry-Forward**: Buffer → Move → Deliver when contact found

**PDR (Packet Delivery Ratio)**: Global = totalDelivered / totalGenerated × 100%
(calculated across the entire network, not per-node)

**Random Waypoint Mobility**: Drone picks random (x,y), flies there
at 15-20 m/s, pauses briefly, picks next point. Repeat.

**Buffer Eviction**: When buffer full, lowest-priority oldest message
is dropped first. Emergency messages (priority=3) survive longest.

**TTL (Time-to-Live)**: Messages expire after 200-350 sim-seconds.

---

## OMNeT++ Version Compatibility
Tested and designed for: **OMNeT++ 6.4.0**
Should also work with: OMNeT++ 6.x series
