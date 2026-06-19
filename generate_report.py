#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================
  generate_report.py  —  DTN Report Generator (REAL DATA ONLY)
================================================================
Reads `results/dtn_results.csv` produced by `dtn_simulate.py` and
generates a self-contained HTML dashboard with interactive Chart.js
charts and a fully responsive light-green sidebar layout.

NO FAKE / RANDOM DATA FALLBACK.  If no CSV is found the script exits
with a clear error message telling you to run dtn_simulate.py first.

Works on Windows / Linux / macOS.  Uses only the standard library.

Usage (Windows):
    python generate_report.py
    python generate_report.py results/dtn_results.csv
    python generate_report.py results/dtn_results.csv DTN_Report.html
================================================================
"""

import os
import sys
import csv
import json
import datetime
from collections import defaultdict


# ================================================================
#  DATA LOADER  (CSV produced by dtn_simulate.py)
# ================================================================
def load_csv(path):
    """
    Returns:
      configs: dict config_name -> list[dict]  (one dict per node)
    """
    if not os.path.isfile(path):
        return None

    configs = defaultdict(list)
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                configs[row["config"]].append({
                    "node":          row["node"],
                    "type":          row["type"],
                    "scenario":      row.get("scenario", ""),
                    "generated":     int(row["generated"]),
                    "emergency_gen": int(row["emergencyGen"]),
                    "normal_gen":    int(row["normalGen"]),
                    "delivered":     int(row["delivered"]),
                    "emergency_del": int(row["emergencyDel"]),
                    "normal_del":    int(row["normalDel"]),
                    "dropped":       int(row["dropped"]),
                    "stored":        int(row["stored"]),
                    "pdr":           float(row["pdr"]),
                    "emergency_pdr": float(row["emergencyPdr"]),
                    "avg_delay":     float(row["avgDelay"]),
                    "avg_hops":      float(row["avgHops"]),
                    "battery":       float(row["battery"]),
                    "altitude":      int(row["altitude"]),
                    "coverage":      int(row["coverageRadius"]),
                })
            except (KeyError, ValueError) as e:
                print(f"[WARN] Skipping malformed CSV row: {e}")
                continue
    return dict(configs)


# ================================================================
#  AGGREGATE PER CONFIG
# ================================================================
def aggregate(configs):
    summary = []
    for cfg_name, rows in configs.items():
        tot_gen      = sum(r["generated"]     for r in rows)
        tot_dlv      = sum(r["delivered"]     for r in rows)
        tot_drop     = sum(r["dropped"]       for r in rows)
        tot_stored   = sum(r["stored"]        for r in rows)
        tot_emer_gen = sum(r["emergency_gen"] for r in rows)
        tot_emer_del = sum(r["emergency_del"] for r in rows)
        tot_norm_gen = sum(r["normal_gen"]    for r in rows)
        tot_norm_del = sum(r["normal_del"]    for r in rows)

        pdr      = (100.0 * tot_dlv      / tot_gen)      if tot_gen      else 0.0
        emer_pdr = (100.0 * tot_emer_del / tot_emer_gen) if tot_emer_gen else 0.0
        norm_pdr = (100.0 * tot_norm_del / tot_norm_gen) if tot_norm_gen else 0.0

        delays = [r["avg_delay"] for r in rows if r["avg_delay"] > 0]
        hops   = [r["avg_hops"]  for r in rows if r["avg_hops"]  > 0]
        avg_delay = sum(delays) / len(delays) if delays else 0.0
        avg_hops  = sum(hops)   / len(hops)   if hops   else 0.0
        avg_batt  = sum(r["battery"] for r in rows) / len(rows) if rows else 0.0

        mobile = [r for r in rows if r["type"] == "mobile"]
        drones = [r for r in rows if r["type"] == "drone"]
        m_batt = sum(r["battery"] for r in mobile) / len(mobile) if mobile else 0
        d_batt = sum(r["battery"] for r in drones) / len(drones) if drones else 0

        summary.append({
            "config":         cfg_name,
            "pdr":            round(pdr, 2),
            "emergency_pdr":  round(emer_pdr, 2),
            "normal_pdr":     round(norm_pdr, 2),
            "avg_delay":      round(avg_delay, 3),
            "avg_hops":       round(avg_hops, 2),
            "total_gen":      tot_gen,
            "total_dlv":      tot_dlv,
            "total_drop":     tot_drop,
            "total_stored":   tot_stored,
            "emergency_gen":  tot_emer_gen,
            "emergency_del":  tot_emer_del,
            "normal_gen":     tot_norm_gen,
            "normal_del":     tot_norm_del,
            "avg_battery":    round(avg_batt, 1),
            "mobile_battery": round(m_batt, 1),
            "drone_battery":  round(d_batt, 1),
        })
    return summary


# ================================================================
#  HTML TEMPLATE  (light-green dashboard, sidebar, KPI cards)
# ================================================================
HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>MeshDTN — Drone-Assisted DTN Dashboard</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<style>
/* ============= DESIGN TOKENS ============= */
:root {
  --bg-page:        #f0fdf4;       /* cream-green background */
  --bg-card:        #ffffff;
  --bg-sidebar:     #ffffff;
  --bg-header:      #ffffff;
  --border:         #e5e7eb;
  --border-soft:    #f1f5f9;
  --text-primary:   #1f2937;
  --text-secondary: #6b7280;
  --text-muted:     #9ca3af;

  --brand:          #10b981;       /* primary emerald */
  --brand-dark:     #059669;
  --brand-light:    #d1fae5;
  --brand-bg:       #ecfdf5;
  --accent-blue:    #3b82f6;
  --accent-orange:  #f59e0b;
  --accent-red:     #ef4444;
  --accent-purple:  #8b5cf6;

  --shadow-sm:      0 1px 2px rgba(15, 23, 42, 0.04);
  --shadow-md:      0 4px 12px rgba(15, 23, 42, 0.06);
  --shadow-lg:      0 10px 25px rgba(15, 23, 42, 0.08);
  --radius-sm:      8px;
  --radius-md:      12px;
  --radius-lg:      16px;
}

* { box-sizing: border-box; margin: 0; padding: 0; }

html, body {
  background: var(--bg-page);
  color: var(--text-primary);
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, system-ui, sans-serif;
  font-size: 14px;
  line-height: 1.55;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

/* ============= LAYOUT ============= */
.app {
  display: grid;
  grid-template-columns: 240px 1fr;
  min-height: 100vh;
}

/* ---------- SIDEBAR ---------- */
.sidebar {
  background: var(--bg-sidebar);
  border-right: 1px solid var(--border);
  padding: 24px 16px;
  position: sticky;
  top: 0;
  height: 100vh;
  overflow-y: auto;
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 8px 20px;
  border-bottom: 1px solid var(--border-soft);
  margin-bottom: 18px;
}
.brand .logo {
  width: 36px;
  height: 36px;
  background: linear-gradient(135deg, #10b981, #34d399);
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-weight: 800;
  font-size: 16px;
  box-shadow: 0 4px 10px rgba(16, 185, 129, 0.3);
}
.brand .name { font-weight: 700; font-size: 15px; color: var(--text-primary); }
.brand .tag  { font-size: 11px; color: var(--text-muted); }

.nav-section { margin-bottom: 22px; }
.nav-section .label {
  font-size: 10px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--text-muted);
  padding: 0 8px 8px;
}
.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 12px;
  border-radius: var(--radius-sm);
  color: var(--text-secondary);
  text-decoration: none;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.15s;
  margin-bottom: 2px;
}
.nav-item:hover { background: var(--brand-bg); color: var(--brand-dark); }
.nav-item.active {
  background: var(--brand-bg);
  color: var(--brand-dark);
  font-weight: 600;
}
.nav-item .ico { width: 16px; text-align: center; }

.sidebar-footer {
  margin-top: auto;
  padding: 14px 8px 0;
  border-top: 1px solid var(--border-soft);
  font-size: 11px;
  color: var(--text-muted);
}

/* ---------- MAIN ---------- */
.main {
  padding: 24px 32px 48px;
  min-width: 0;
}

/* ---------- HEADER ---------- */
.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 22px;
  background: var(--bg-header);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-sm);
  border: 1px solid var(--border);
  margin-bottom: 22px;
}
.header h1 {
  font-size: 20px;
  font-weight: 700;
  color: var(--text-primary);
}
.header .sub {
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 2px;
}
.header .date-badge {
  display: flex;
  align-items: center;
  gap: 8px;
  background: var(--brand-bg);
  color: var(--brand-dark);
  padding: 6px 12px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 600;
}

/* ---------- SECTION TITLE ---------- */
.section-title {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 15px;
  font-weight: 700;
  color: var(--text-primary);
  margin: 26px 0 14px;
}
.section-title::before {
  content: '';
  width: 4px;
  height: 16px;
  background: var(--brand);
  border-radius: 2px;
}

/* ---------- KPI CARDS (top row) ---------- */
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 6px;
}
@media (max-width: 1100px) { .kpi-grid { grid-template-columns: repeat(2, 1fr); } }
@media (max-width: 640px)  { .kpi-grid { grid-template-columns: 1fr; } }

.kpi {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 18px 20px;
  box-shadow: var(--shadow-sm);
  display: flex;
  align-items: center;
  gap: 14px;
  transition: transform 0.15s, box-shadow 0.15s;
}
.kpi:hover { transform: translateY(-2px); box-shadow: var(--shadow-md); }

.kpi .ico {
  width: 46px;
  height: 46px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  flex-shrink: 0;
}
.kpi .ico.green   { background: var(--brand-bg);    color: var(--brand-dark); }
.kpi .ico.blue    { background: #eff6ff;            color: var(--accent-blue); }
.kpi .ico.orange  { background: #fffbeb;            color: var(--accent-orange); }
.kpi .ico.purple  { background: #f5f3ff;            color: var(--accent-purple); }

.kpi .meta { min-width: 0; }
.kpi .value {
  font-size: 24px;
  font-weight: 800;
  color: var(--text-primary);
  line-height: 1.1;
  letter-spacing: -0.01em;
}
.kpi .label {
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 4px;
}
.kpi .delta {
  font-size: 11px;
  font-weight: 600;
  margin-top: 2px;
}
.kpi .delta.up    { color: var(--brand-dark); }
.kpi .delta.down  { color: var(--accent-red); }

/* ---------- SUMMARY CARDS (right of KPIs) ---------- */
.summary-row {
  display: grid;
  grid-template-columns: 1.4fr 1fr;
  gap: 16px;
  margin: 18px 0;
}
@media (max-width: 900px) { .summary-row { grid-template-columns: 1fr; } }

.card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 20px;
  box-shadow: var(--shadow-sm);
}
.card .card-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
  margin-bottom: 14px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.card .card-title .pill {
  font-size: 10px;
  background: var(--brand-bg);
  color: var(--brand-dark);
  padding: 2px 8px;
  border-radius: 10px;
  font-weight: 600;
}

/* ---------- CIRCULAR GAUGE GRID ---------- */
.gauge-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 14px;
}
@media (max-width: 900px) { .gauge-grid { grid-template-columns: 1fr; } }

.gauge-card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 18px;
  text-align: center;
  box-shadow: var(--shadow-sm);
}
.gauge-card .gname {
  font-size: 12px;
  color: var(--text-secondary);
  margin-bottom: 10px;
  font-weight: 600;
}
.gauge {
  width: 110px;
  height: 110px;
  margin: 0 auto;
  position: relative;
}
.gauge svg { transform: rotate(-90deg); }
.gauge .track  { stroke: var(--border-soft); stroke-width: 10; fill: none; }
.gauge .bar    { stroke-width: 10; fill: none; stroke-linecap: round; transition: stroke-dashoffset 1.2s ease; }
.gauge .center {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-direction: column;
}
.gauge .center .pct {
  font-size: 22px;
  font-weight: 800;
  color: var(--text-primary);
}
.gauge .center .sub {
  font-size: 10px;
  color: var(--text-muted);
}
.gauge-card .foot {
  margin-top: 10px;
  font-size: 11px;
  color: var(--text-secondary);
}
.gauge-card .foot .up   { color: var(--brand-dark); font-weight: 600; }
.gauge-card .foot .down { color: var(--accent-red); font-weight: 600; }

/* ---------- CHARTS GRID ---------- */
.chart-grid-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin: 16px 0;
}
@media (max-width: 900px) { .chart-grid-2 { grid-template-columns: 1fr; } }

.chart-card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 20px;
  box-shadow: var(--shadow-sm);
}
.chart-card .title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
  margin-bottom: 16px;
}
.chart-card canvas { max-height: 260px; }

/* ---------- DARK STAT BLOCKS ---------- */
.stat-blocks {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
  margin: 18px 0;
}
@media (max-width: 900px) { .stat-blocks { grid-template-columns: repeat(2, 1fr); } }

.stat-block {
  background: linear-gradient(135deg, #064e3b 0%, #065f46 100%);
  border-radius: var(--radius-md);
  padding: 18px;
  color: #d1fae5;
  box-shadow: var(--shadow-md);
}
.stat-block .label {
  font-size: 11px;
  color: #a7f3d0;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  font-weight: 600;
}
.stat-block .value {
  font-size: 22px;
  font-weight: 800;
  color: #fff;
  margin-top: 6px;
  letter-spacing: -0.01em;
}
.stat-block .delta {
  font-size: 11px;
  color: #6ee7b7;
  margin-top: 4px;
}
.stat-block .delta.bad { color: #fca5a5; }

/* ---------- TABLE ---------- */
.table-wrap {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 8px;
  box-shadow: var(--shadow-sm);
  overflow-x: auto;
  margin: 16px 0;
}
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}
thead th {
  background: var(--brand-bg);
  color: var(--brand-dark);
  font-weight: 600;
  text-align: left;
  padding: 12px 14px;
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  border-bottom: 1px solid var(--border);
}
tbody td {
  padding: 11px 14px;
  border-bottom: 1px solid var(--border-soft);
  color: var(--text-primary);
}
tbody tr:last-child td { border-bottom: none; }
tbody tr:hover td { background: var(--brand-bg); }

.badge {
  display: inline-block;
  padding: 3px 9px;
  border-radius: 20px;
  font-size: 11px;
  font-weight: 700;
}
.badge.hi  { background: #d1fae5; color: #047857; }
.badge.mid { background: #fef3c7; color: #b45309; }
.badge.lo  { background: #fee2e2; color: #b91c1c; }

/* ---------- FOOTER ---------- */
.footer {
  margin-top: 30px;
  padding: 18px 22px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  text-align: center;
  color: var(--text-muted);
  font-size: 12px;
}
.footer a { color: var(--brand-dark); text-decoration: none; }

/* ---------- MOBILE TOGGLE ---------- */
.menu-btn { display: none; }
@media (max-width: 900px) {
  .app { grid-template-columns: 1fr; }
  .sidebar {
    position: fixed;
    left: -260px;
    z-index: 100;
    transition: left 0.25s ease;
    box-shadow: var(--shadow-lg);
  }
  .sidebar.open { left: 0; }
  .menu-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 38px;
    height: 38px;
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 10px;
    cursor: pointer;
    font-size: 18px;
    color: var(--text-primary);
  }
}
</style>
</head>
<body>

<div class="app">

  <!-- ============== SIDEBAR ============== -->
  <aside class="sidebar" id="sidebar">
    <div class="brand">
      <div class="logo">M</div>
      <div>
        <div class="name">MeshDTN</div>
        <div class="tag">Drone-Assisted DTN</div>
      </div>
    </div>

    <div class="nav-section">
      <div class="label">Overview</div>
      <a class="nav-item active" onclick="scrollToId('top')">
        <span class="ico">📊</span> Dashboard
      </a>
      <a class="nav-item" onclick="scrollToId('kpis')">
        <span class="ico">🎯</span> KPIs
      </a>
      <a class="nav-item" onclick="scrollToId('algorithms')">
        <span class="ico">🛰️</span> Algorithms
      </a>
    </div>

    <div class="nav-section">
      <div class="label">Analysis</div>
      <a class="nav-item" onclick="scrollToId('pdr-section')">
        <span class="ico">📈</span> PDR Comparison
      </a>
      <a class="nav-item" onclick="scrollToId('delay-section')">
        <span class="ico">⏱️</span> Delay &amp; Hops
      </a>
      <a class="nav-item" onclick="scrollToId('pernode-section')">
        <span class="ico">📡</span> Per-Node Stats
      </a>
      <a class="nav-item" onclick="scrollToId('battery-section')">
        <span class="ico">🔋</span> Battery
      </a>
    </div>

    <div class="nav-section">
      <div class="label">Reports</div>
      <a class="nav-item" onclick="scrollToId('table-section')">
        <span class="ico">📋</span> Detailed Table
      </a>
      <a class="nav-item" onclick="scrollToId('winner-section')">
        <span class="ico">🏆</span> Best Performers
      </a>
    </div>

    <div class="sidebar-footer">
      Generated<br>
      <span id="gentime"></span>
    </div>
  </aside>

  <!-- ============== MAIN ============== -->
  <main class="main" id="top">

    <!-- HEADER -->
    <div class="header">
      <div style="display:flex; align-items:center; gap:12px;">
        <button class="menu-btn" onclick="toggleSidebar()">☰</button>
        <div>
          <h1>DTN Simulation Dashboard</h1>
          <div class="sub">Drone-Assisted Delay Tolerant Network · __TOTALNODES__ nodes · __TOTALCFG__ configurations</div>
        </div>
      </div>
      <div class="date-badge">📅 <span id="dateline"></span></div>
    </div>

    <!-- KPI ROW -->
    <div id="kpis">
      <div class="section-title">Network Overview</div>
      <div class="kpi-grid" id="kpiGrid"></div>
    </div>

    <!-- SUMMARY ROW: bar chart + circular gauges -->
    <div class="summary-row">
      <div class="card">
        <div class="card-title">
          PDR by Algorithm — Bar Summary
          <span class="pill">Real Data</span>
        </div>
        <canvas id="pdrBar"></canvas>
      </div>

      <div class="card">
        <div class="card-title">
          Top 3 Algorithms — Circular Gauges
          <span class="pill">PDR</span>
        </div>
        <div class="gauge-grid" id="gaugeGrid"></div>
      </div>
    </div>

    <!-- DARK STAT BLOCKS -->
    <div class="section-title">Network Activity</div>
    <div class="stat-blocks" id="statBlocks"></div>

    <!-- PDR + Emergency PDR -->
    <div id="pdr-section">
      <div class="section-title">Packet Delivery Ratio — Detailed Comparison</div>
      <div class="chart-grid-2">
        <div class="chart-card">
          <div class="title">Overall PDR vs Emergency PDR (grouped)</div>
          <canvas id="pdrGrouped"></canvas>
        </div>
        <div class="chart-card">
          <div class="title">PDR per Mobile Node (multi-algorithm)</div>
          <canvas id="perNodePdr"></canvas>
        </div>
      </div>
    </div>

    <!-- Delay & Hops -->
    <div id="delay-section">
      <div class="section-title">End-to-End Delay &amp; Hop Count</div>
      <div class="chart-grid-2">
        <div class="chart-card">
          <div class="title">Average Delay (seconds) by Algorithm</div>
          <canvas id="delayChart"></canvas>
        </div>
        <div class="chart-card">
          <div class="title">Average Hop Count by Algorithm</div>
          <canvas id="hopChart"></canvas>
        </div>
      </div>
    </div>

    <!-- Per-Node -->
    <div id="pernode-section">
      <div class="section-title">Per-Node Performance</div>
      <div class="chart-grid-2">
        <div class="chart-card">
          <div class="title">Generated vs Delivered per Node (Epidemic)</div>
          <canvas id="genDeliverChart"></canvas>
        </div>
        <div class="chart-card">
          <div class="title">Buffer Stored per Node (all configs)</div>
          <canvas id="storedChart"></canvas>
        </div>
      </div>
    </div>

    <!-- Battery -->
    <div id="battery-section">
      <div class="section-title">Battery Consumption</div>
      <div class="chart-grid-2">
        <div class="chart-card">
          <div class="title">Avg Battery Remaining (Mobile vs Drone)</div>
          <canvas id="battChart"></canvas>
        </div>
        <div class="chart-card">
          <div class="title">Dropped Packets per Config</div>
          <canvas id="dropChart"></canvas>
        </div>
      </div>
    </div>

    <!-- Winners / Best performers -->
    <div id="winner-section">
      <div class="section-title">Best Performers</div>
      <div class="gauge-grid" id="winnersGrid"></div>
    </div>

    <!-- Detailed table -->
    <div id="table-section">
      <div class="section-title">Detailed Node Statistics</div>

      <!-- Per-node breakdown chart -->
      <div class="card" style="background:#fff;border:1px solid #e5e7eb;border-radius:14px;padding:20px;margin-bottom:20px;">
        <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px;margin-bottom:12px;">
          <div>
            <div style="font-weight:600;color:#111827;font-size:1rem;">Per-Node Breakdown</div>
            <div style="font-size:0.82rem;color:#6b7280;margin-top:2px;">Generated vs Delivered vs Dropped per node, per config (mobile nodes)</div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
            <label style="font-size:0.78rem;color:#6b7280;">Config:</label>
            <select id="nodeBreakdownCfg" style="padding:6px 10px;border:1px solid #d1d5db;border-radius:8px;background:#fff;font-size:0.82rem;cursor:pointer;"></select>
            <label style="font-size:0.78rem;color:#6b7280;margin-left:6px;">Metric:</label>
            <select id="nodeBreakdownMetric" style="padding:6px 10px;border:1px solid #d1d5db;border-radius:8px;background:#fff;font-size:0.82rem;cursor:pointer;">
              <option value="gen_del_drop">Generated / Delivered / Dropped</option>
              <option value="pdr">PDR %</option>
              <option value="emergency">Emergency PDR %</option>
              <option value="delay">Avg Delay (s)</option>
              <option value="hops">Avg Hops</option>
              <option value="battery">Battery Left</option>
            </select>
          </div>
        </div>
        <div style="position:relative;height:340px;">
          <canvas id="nodeBreakdownChart"></canvas>
        </div>
      </div>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Config</th><th>Node</th><th>Type</th>
              <th>Gen</th><th>Dlv</th><th>Drop</th>
              <th>Stored</th><th>PDR %</th><th>Emer %</th>
              <th>Delay</th><th>Hops</th><th>Battery</th>
            </tr>
          </thead>
          <tbody id="tableBody"></tbody>
        </table>
      </div>
    </div>

    <!-- Footer -->
    <div class="footer">
      MeshDTN &nbsp;·&nbsp; Drone-Assisted Delay Tolerant Network Simulation &nbsp;·&nbsp;
      Real simulation data from <code>dtn_simulate.py</code> &nbsp;·&nbsp;
      Charts powered by Chart.js
    </div>

  </main>
</div>

<script>
// ================================================================
//  DATA  (injected by Python)
// ================================================================
const SUMMARY   = __SUMMARY__;
const PER_NODE  = __PER_NODE__;
const METADATA  = __METADATA__;

// ---------- helpers ----------
function avg(arr){ return arr.length ? arr.reduce((a,b)=>a+b,0)/arr.length : 0; }
function scrollToId(id){ document.getElementById(id).scrollIntoView({behavior:'smooth',block:'start'}); }
function toggleSidebar(){ document.getElementById('sidebar').classList.toggle('open'); }
document.getElementById('gentime').textContent  = new Date(METADATA.generated).toLocaleString();
document.getElementById('dateline').textContent = new Date().toLocaleDateString(undefined,{year:'numeric',month:'short',day:'numeric'});

// ---------- Chart.js defaults ----------
Chart.defaults.font.family    = "'Inter', system-ui, sans-serif";
Chart.defaults.font.size      = 12;
Chart.defaults.color          = '#6b7280';
Chart.defaults.borderColor    = '#e5e7eb';
Chart.defaults.plugins.tooltip.backgroundColor = '#1f2937';
Chart.defaults.plugins.tooltip.titleColor  = '#ffffff';
Chart.defaults.plugins.tooltip.bodyColor   = '#d1fae5';
Chart.defaults.plugins.tooltip.padding     = 10;
Chart.defaults.plugins.tooltip.cornerRadius= 8;

// Algorithm colors
const PALETTE = {
  'Epidemic':               '#10b981',
  'SprayAndWait':           '#f59e0b',
  'DroneAssisted':          '#3b82f6',
  'DroneAssistedFlood':     '#8b5cf6',
  'DroneAssistedHighAlt':   '#06b6d4',
  'DroneAssistedEnergyCrit':'#ef4444',
};
function colorFor(name){ return PALETTE[name] || '#6b7280'; }

// ================================================================
//  KPI CARDS
// ================================================================
(function buildKPIs(){
  const cfgCount = SUMMARY.length;
  const bestPDR  = SUMMARY.reduce((a,b)=>a.pdr>b.pdr?a:b, SUMMARY[0]||{pdr:0});
  const bestDelay= SUMMARY.reduce((a,b)=>a.avg_delay<b.avg_delay?a:b, SUMMARY[0]||{avg_delay:0});
  const totalDlv = SUMMARY.reduce((s,c)=>s+c.total_dlv, 0);
  const totalGen = SUMMARY.reduce((s,c)=>s+c.total_gen, 0);

  const cards = [
    {ico:'📈', cls:'green',  val: bestPDR.pdr.toFixed(1)+'%',
     label:'Best PDR ('+bestPDR.config+')',
     delta:'Across '+cfgCount+' configs', deltaCls:'up'},
    {ico:'⚡', cls:'blue',   val: bestDelay.avg_delay.toFixed(2)+'s',
     label:'Lowest Delay ('+bestDelay.config+')',
     delta:'Network-wide average', deltaCls:'up'},
    {ico:'📦', cls:'orange', val: totalDlv.toLocaleString(),
     label:'Total Packets Delivered',
     delta:'Out of '+totalGen.toLocaleString()+' generated', deltaCls:'up'},
    {ico:'🛰️', cls:'purple', val: cfgCount,
     label:'Routing Configurations',
     delta:'Including flood &amp; energy-critical', deltaCls:'up'},
  ];
  document.getElementById('kpiGrid').innerHTML = cards.map(c=>`
    <div class="kpi">
      <div class="ico ${c.cls}">${c.ico}</div>
      <div class="meta">
        <div class="value">${c.val}</div>
        <div class="label">${c.label}</div>
        <div class="delta ${c.deltaCls}">${c.delta}</div>
      </div>
    </div>`).join('');
})();

// ================================================================
//  PDR BAR
// ================================================================
new Chart(document.getElementById('pdrBar'),{
  type:'bar',
  data:{
    labels: SUMMARY.map(c=>c.config),
    datasets:[{
      label:'PDR (%)',
      data: SUMMARY.map(c=>c.pdr),
      backgroundColor: SUMMARY.map(c=>colorFor(c.config)),
      borderRadius:6, borderSkipped:false,
    }]
  },
  options:{
    responsive:true,
    plugins:{legend:{display:false}},
    scales:{
      y:{min:0,max:100,ticks:{callback:v=>v+'%'},grid:{color:'#f1f5f9'}},
      x:{grid:{display:false},ticks:{font:{size:10}}}
    }
  }
});

// ================================================================
//  CIRCULAR GAUGES (top 3 PDR)
// ================================================================
(function buildGauges(){
  const top3 = [...SUMMARY].sort((a,b)=>b.pdr-a.pdr).slice(0,3);
  document.getElementById('gaugeGrid').innerHTML = top3.map(c=>{
    const pct = Math.min(100, c.pdr);
    const circ = 2*Math.PI*48;
    const off = circ * (1 - pct/100);
    const col = colorFor(c.config);
    return `
      <div class="gauge-card">
        <div class="gname">${c.config}</div>
        <div class="gauge">
          <svg width="110" height="110">
            <circle class="track" cx="55" cy="55" r="48"/>
            <circle class="bar"   cx="55" cy="55" r="48" stroke="${col}"
                    stroke-dasharray="${circ}" stroke-dashoffset="${off}"/>
          </svg>
          <div class="center">
            <div class="pct" style="color:${col}">${pct.toFixed(1)}%</div>
            <div class="sub">PDR</div>
          </div>
        </div>
        <div class="foot">Emergency: <span class="up">${c.emergency_pdr.toFixed(1)}%</span></div>
        <div class="foot">Delay: <span>${c.avg_delay.toFixed(2)}s</span></div>
      </div>`;
  }).join('');
})();

// ================================================================
//  STAT BLOCKS (dark cards)
// ================================================================
(function buildStatBlocks(){
  const totalGen  = SUMMARY.reduce((s,c)=>s+c.total_gen, 0);
  const totalDlv  = SUMMARY.reduce((s,c)=>s+c.total_dlv, 0);
  const totalDrop = SUMMARY.reduce((s,c)=>s+c.total_drop, 0);
  const totalEmDlv= SUMMARY.reduce((s,c)=>s+c.emergency_del, 0);
  const overallPDR= (100*totalDlv/totalGen).toFixed(1);
  const dropPct   = (100*totalDrop/(totalDlv+totalDrop)).toFixed(1);

  const blocks = [
    {label:'Total Generated',  value: totalGen.toLocaleString(),  delta:'Across all configs'},
    {label:'Total Delivered',  value: totalDlv.toLocaleString(),  delta: overallPDR+'% overall PDR'},
    {label:'Total Dropped',    value: totalDrop.toLocaleString(), delta: dropPct+'% loss', cls:'bad'},
    {label:'Emergency Delivered', value: totalEmDlv.toLocaleString(), delta:'Priority packets saved'},
  ];
  document.getElementById('statBlocks').innerHTML = blocks.map(b=>`
    <div class="stat-block">
      <div class="label">${b.label}</div>
      <div class="value">${b.value}</div>
      <div class="delta ${b.cls||''}">${b.delta}</div>
    </div>`).join('');
})();

// ================================================================
//  GROUPED PDR + EMERGENCY PDR
// ================================================================
new Chart(document.getElementById('pdrGrouped'),{
  type:'bar',
  data:{
    labels: SUMMARY.map(c=>c.config),
    datasets:[
      {label:'Overall PDR (%)',    data:SUMMARY.map(c=>c.pdr),
       backgroundColor:'#10b981', borderRadius:6},
      {label:'Emergency PDR (%)',  data:SUMMARY.map(c=>c.emergency_pdr),
       backgroundColor:'#ef4444', borderRadius:6},
    ]
  },
  options:{
    responsive:true,
    plugins:{legend:{position:'top',labels:{usePointStyle:true,pointStyle:'circle'}}},
    scales:{
      y:{min:0,max:100,ticks:{callback:v=>v+'%'},grid:{color:'#f1f5f9'}},
      x:{grid:{display:false},ticks:{font:{size:10}}}
    }
  }
});

// ================================================================
//  PER-NODE PDR (mobile only — first 3 configs)
// ================================================================
(function buildPerNodePdr(){
  const mobileNodes = [...new Set(PER_NODE.filter(r=>r.type==='mobile').map(r=>r.node))]
    .sort((a,b)=>parseInt(a.slice(1))-parseInt(b.slice(1)));
  const cfgs = SUMMARY.slice(0,3).map(c=>c.config);
  new Chart(document.getElementById('perNodePdr'),{
    type:'line',
    data:{
      labels: mobileNodes,
      datasets: cfgs.map(c=>({
        label:c,
        data: mobileNodes.map(n=>{
          const row = PER_NODE.find(r=>r.config===c && r.node===n);
          return row ? row.pdr : 0;
        }),
        borderColor: colorFor(c),
        backgroundColor: colorFor(c)+'20',
        tension:0.3, fill:false, pointRadius:3, borderWidth:2,
      }))
    },
    options:{
      responsive:true,
      plugins:{legend:{position:'top',labels:{usePointStyle:true,pointStyle:'circle'}}},
      scales:{
        y:{min:0,max:100,ticks:{callback:v=>v+'%'},grid:{color:'#f1f5f9'}},
        x:{grid:{display:false},ticks:{font:{size:10}}}
      }
    }
  });
})();

// ================================================================
//  DELAY + HOPS
// ================================================================
new Chart(document.getElementById('delayChart'),{
  type:'bar',
  data:{
    labels: SUMMARY.map(c=>c.config),
    datasets:[{
      label:'Avg Delay (s)',
      data: SUMMARY.map(c=>c.avg_delay),
      backgroundColor: SUMMARY.map(c=>colorFor(c.config)),
      borderRadius:6,
    }]
  },
  options:{
    responsive:true,plugins:{legend:{display:false}},
    scales:{y:{ticks:{callback:v=>v+'s'},grid:{color:'#f1f5f9'}},
            x:{grid:{display:false},ticks:{font:{size:10}}}}
  }
});
new Chart(document.getElementById('hopChart'),{
  type:'bar',
  data:{
    labels: SUMMARY.map(c=>c.config),
    datasets:[{
      label:'Avg Hops',
      data: SUMMARY.map(c=>c.avg_hops),
      backgroundColor: SUMMARY.map(c=>colorFor(c.config)),
      borderRadius:6,
    }]
  },
  options:{
    responsive:true,plugins:{legend:{display:false}},
    scales:{y:{beginAtZero:true,grid:{color:'#f1f5f9'}},
            x:{grid:{display:false},ticks:{font:{size:10}}}}
  }
});

// ================================================================
//  GENERATED vs DELIVERED (Epidemic per node)
// ================================================================
(function buildGenDeliver(){
  const mobileNodes = [...new Set(PER_NODE.filter(r=>r.type==='mobile').map(r=>r.node))]
    .sort((a,b)=>parseInt(a.slice(1))-parseInt(b.slice(1)));
  const cfg = 'Epidemic';
  new Chart(document.getElementById('genDeliverChart'),{
    type:'bar',
    data:{
      labels: mobileNodes,
      datasets:[
        {label:'Generated', data: mobileNodes.map(n=>{
            const r=PER_NODE.find(x=>x.config===cfg&&x.node===n); return r?r.generated:0;
          }), backgroundColor:'#3b82f6', borderRadius:4},
        {label:'Delivered', data: mobileNodes.map(n=>{
            const r=PER_NODE.find(x=>x.config===cfg&&x.node===n); return r?r.delivered:0;
          }), backgroundColor:'#10b981', borderRadius:4},
      ]
    },
    options:{
      responsive:true,
      plugins:{legend:{position:'top',labels:{usePointStyle:true,pointStyle:'circle'}}},
      scales:{y:{beginAtZero:true,grid:{color:'#f1f5f9'}},
              x:{grid:{display:false},ticks:{font:{size:10}}}}
    }
  });
})();

// ================================================================
//  STORED PACKETS PER NODE (all configs)
// ================================================================
(function buildStored(){
  const mobileNodes = [...new Set(PER_NODE.filter(r=>r.type==='mobile').map(r=>r.node))]
    .sort((a,b)=>parseInt(a.slice(1))-parseInt(b.slice(1)));
  const cfgs = SUMMARY.map(c=>c.config);
  new Chart(document.getElementById('storedChart'),{
    type:'bar',
    data:{
      labels: mobileNodes,
      datasets: cfgs.map(c=>({
        label:c,
        data: mobileNodes.map(n=>{
          const r=PER_NODE.find(x=>x.config===c&&x.node===n);
          return r?r.stored:0;
        }),
        backgroundColor: colorFor(c)+'cc', borderRadius:3,
      }))
    },
    options:{
      responsive:true,
      plugins:{legend:{position:'top',labels:{usePointStyle:true,pointStyle:'circle',font:{size:10}}}},
      scales:{y:{beginAtZero:true,grid:{color:'#f1f5f9'}},
              x:{grid:{display:false},ticks:{font:{size:10}}}}
    }
  });
})();

// ================================================================
//  BATTERY (mobile vs drone) per config
// ================================================================
new Chart(document.getElementById('battChart'),{
  type:'bar',
  data:{
    labels: SUMMARY.map(c=>c.config),
    datasets:[
      {label:'Mobile Battery',  data:SUMMARY.map(c=>c.mobile_battery),
       backgroundColor:'#10b981', borderRadius:6},
      {label:'Drone Battery',   data:SUMMARY.map(c=>c.drone_battery),
       backgroundColor:'#3b82f6', borderRadius:6},
    ]
  },
  options:{
    responsive:true,
    plugins:{legend:{position:'top',labels:{usePointStyle:true,pointStyle:'circle'}}},
    scales:{y:{beginAtZero:true,grid:{color:'#f1f5f9'}},
            x:{grid:{display:false},ticks:{font:{size:10}}}}
  }
});

// ================================================================
//  DROPPED PACKETS per config
// ================================================================
new Chart(document.getElementById('dropChart'),{
  type:'bar',
  data:{
    labels: SUMMARY.map(c=>c.config),
    datasets:[{
      label:'Dropped Packets',
      data: SUMMARY.map(c=>c.total_drop),
      backgroundColor: SUMMARY.map(c=>colorFor(c.config)),
      borderRadius:6,
    }]
  },
  options:{
    responsive:true,plugins:{legend:{display:false}},
    scales:{y:{beginAtZero:true,grid:{color:'#f1f5f9'}},
            x:{grid:{display:false},ticks:{font:{size:10}}}}
  }
});

// ================================================================
//  WINNERS GRID (3 best performers)
// ================================================================
(function buildWinners(){
  const bestPDR    = [...SUMMARY].sort((a,b)=>b.pdr-a.pdr)[0];
  const bestEmer   = [...SUMMARY].sort((a,b)=>b.emergency_pdr-a.emergency_pdr)[0];
  const bestDelay  = [...SUMMARY].sort((a,b)=>a.avg_delay-b.avg_delay)[0];
  const bestBatt   = [...SUMMARY].sort((a,b)=>b.avg_battery-a.avg_battery)[0];

  const winners = [
    {title:'🏆 Best PDR',           cfg:bestPDR,    metric:bestPDR.pdr.toFixed(1)+'%',     sub:'Packet Delivery Ratio'},
    {title:'🚑 Best Emergency PDR', cfg:bestEmer,   metric:bestEmer.emergency_pdr.toFixed(1)+'%', sub:'SOS / Medical delivery'},
    {title:'⚡ Lowest Delay',        cfg:bestDelay,  metric:bestDelay.avg_delay.toFixed(2)+'s', sub:'End-to-end latency'},
    {title:'🔋 Most Battery Left',  cfg:bestBatt,   metric:bestBatt.avg_battery.toFixed(0), sub:'Avg remaining battery'},
  ];
  // Limit to top 3 visible (grid is 3 cols) — pick top 3 by importance
  const top3 = winners.slice(0,3);
  document.getElementById('winnersGrid').innerHTML = top3.map(w=>{
    const col = colorFor(w.cfg.config);
    return `
      <div class="gauge-card">
        <div class="gname">${w.title}</div>
        <div class="gauge">
          <svg width="110" height="110">
            <circle class="track" cx="55" cy="55" r="48"/>
            <circle class="bar"   cx="55" cy="55" r="48" stroke="${col}"
                    stroke-dasharray="${2*Math.PI*48}" stroke-dashoffset="0"/>
          </svg>
          <div class="center">
            <div class="pct" style="color:${col}; font-size:18px">${w.metric}</div>
            <div class="sub">${w.cfg.config}</div>
          </div>
        </div>
        <div class="foot">${w.sub}</div>
      </div>`;
  }).join('');
})();

// ================================================================
//  DETAILED TABLE
// ================================================================
(function buildTable(){
  const rows = PER_NODE.slice().sort((a,b)=>{
    if (a.config !== b.config) return a.config.localeCompare(b.config);
    const ai = a.node.startsWith('drone')?999:parseInt(a.node.slice(1));
    const bi = b.node.startsWith('drone')?999:parseInt(b.node.slice(1));
    return ai-bi;
  });
  document.getElementById('tableBody').innerHTML = rows.map(r=>{
    const pdr = r.pdr;
    const badge = pdr>=60?'hi':pdr>=30?'mid':'lo';
    return `<tr>
      <td>${r.config}</td>
      <td><b>${r.node}</b></td>
      <td>${r.type==='drone'?'🛰️ drone':'📱 mobile'}</td>
      <td>${r.generated}</td>
      <td>${r.delivered}</td>
      <td>${r.dropped}</td>
      <td>${r.stored}</td>
      <td><span class="badge ${badge}">${pdr.toFixed(1)}%</span></td>
      <td>${r.emergency_pdr.toFixed(1)}%</td>
      <td>${r.avg_delay.toFixed(3)}s</td>
      <td>${r.avg_hops.toFixed(2)}</td>
      <td>${r.battery.toFixed(0)}</td>
    </tr>`;
  }).join('');
})();

// ================================================================
//  PER-NODE BREAKDOWN CHART (interactive, in Detailed Node Stats)
// ================================================================
(function buildNodeBreakdown(){
  const cfgSelect  = document.getElementById('nodeBreakdownCfg');
  const metSelect  = document.getElementById('nodeBreakdownMetric');
  const canvas     = document.getElementById('nodeBreakdownChart');
  if (!canvas || !cfgSelect || !metSelect) return;

  // Populate config dropdown
  const allCfgs = SUMMARY.map(c=>c.config);
  allCfgs.forEach(c=>{
    const o = document.createElement('option');
    o.value = c; o.textContent = c;
    cfgSelect.appendChild(o);
  });

  // Get all mobile nodes sorted
  const mobileNodes = [...new Set(PER_NODE.filter(r=>r.type==='mobile').map(r=>r.node))]
    .sort((a,b)=>parseInt(a.slice(1))-parseInt(b.slice(1)));

  let chart = null;

  function getData(cfg, metric){
    return mobileNodes.map(n=>{
      const r = PER_NODE.find(x=>x.config===cfg && x.node===n);
      if (!r) return 0;
      switch(metric){
        case 'pdr':       return r.pdr;
        case 'emergency': return r.emergency_pdr;
        case 'delay':     return r.avg_delay;
        case 'hops':      return r.avg_hops;
        case 'battery':   return r.battery;
        default:          return 0;  // handled separately
      }
    });
  }

  function render(){
    const cfg    = cfgSelect.value;
    const metric = metSelect.value;
    const color  = colorFor(cfg);

    if (chart) { chart.destroy(); chart = null; }

    let datasets, yLabel, yMin, yMax, yTickCb;
    if (metric === 'gen_del_drop'){
      const gen  = mobileNodes.map(n=>{const r=PER_NODE.find(x=>x.config===cfg&&x.node===n); return r?r.generated:0;});
      const dlv  = mobileNodes.map(n=>{const r=PER_NODE.find(x=>x.config===cfg&&x.node===n); return r?r.delivered:0;});
      const drop = mobileNodes.map(n=>{const r=PER_NODE.find(x=>x.config===cfg&&x.node===n); return r?r.dropped:0;});
      datasets = [
        {label:'Generated', data:gen,  backgroundColor:'#3b82f6', borderRadius:4},
        {label:'Delivered', data:dlv,  backgroundColor:'#10b981', borderRadius:4},
        {label:'Dropped',   data:drop, backgroundColor:'#ef4444', borderRadius:4},
      ];
      yLabel='Packets'; yMin=0; yMax=undefined; yTickCb=undefined;
    } else {
      const arr = getData(cfg, metric);
      datasets = [{
        label: metric.toUpperCase(), data: arr,
        backgroundColor: color, borderRadius:6
      }];
      if (metric==='pdr' || metric==='emergency'){ yLabel='Percent'; yMin=0; yMax=100; yTickCb=v=>v+'%'; }
      else if (metric==='delay'){ yLabel='Seconds'; yMin=0; yMax=undefined; yTickCb=v=>v+'s'; }
      else if (metric==='hops'){ yLabel='Hops'; yMin=0; yMax=undefined; yTickCb=undefined; }
      else if (metric==='battery'){
        // Battery values across nodes are usually within a narrow band (e.g. 2845–2880 mAh).
        // Anchoring Y-axis at 0 makes the bars look identical (visual flatline).
        // Fix: dynamically compute a tight range that hugs the data so per-node variation is visible.
        yLabel='Battery (mAh)';
        const lo = Math.min(...arr), hi = Math.max(...arr);
        if (hi - lo < 5) { yMin=0; yMax=undefined; }   // all (nearly) equal — fall back to default
        else { yMin = Math.max(0, Math.floor((lo - (hi-lo)*0.5) / 10) * 10);
               yMax = Math.ceil ((hi + (hi-lo)*0.5) / 10) * 10; }
        yTickCb=undefined;
      }
      else { yLabel='Value'; yMin=0; yMax=undefined; yTickCb=undefined; }
    }

    chart = new Chart(canvas, {
      type:'bar',
      data:{ labels: mobileNodes, datasets: datasets },
      options:{
        responsive:true,
        maintainAspectRatio:false,
        interaction:{ mode:'index', intersect:false },
        plugins:{
          legend:{ position:'top', labels:{ usePointStyle:true, pointStyle:'circle', font:{size:11} } },
          tooltip:{ backgroundColor:'#1f2937', padding:10, cornerRadius:8 }
        },
        scales:{
          y:{ min:yMin, max:yMax,
              title:{ display:true, text:yLabel, font:{size:11}, color:'#6b7280' },
              ticks:yTickCb?{callback:yTickCb}:{} , grid:{color:'#f1f5f9'} },
          x:{ title:{ display:true, text:'Mobile node ID', font:{size:11}, color:'#6b7280' },
              grid:{display:false}, ticks:{font:{size:10}} }
        }
      }
    });
  }

  cfgSelect.addEventListener('change', render);
  metSelect.addEventListener('change', render);
  render();
})();
</script>
</body>
</html>
"""


# ================================================================
#  MAIN
# ================================================================
def main():
    csv_path  = sys.argv[1] if len(sys.argv) > 1 else os.path.join("results", "dtn_results.csv")
    out_path  = sys.argv[2] if len(sys.argv) > 2 else "DTN_Report.html"

    print(f"[INFO] Reading CSV: {os.path.abspath(csv_path)}")

    configs = load_csv(csv_path)
    if not configs:
        print()
        print("[ERROR] No CSV data found at: " + csv_path)
        print()
        print("This report generator does NOT use fake/random data.")
        print("Run the simulator first to produce real simulation data:")
        print()
        print("    python dtn_simulate.py")
        print()
        print("Then re-run this script:")
        print()
        print("    python generate_report.py")
        print()
        sys.exit(1)

    summary = aggregate(configs)

    # Per-node flat list for the JS side
    per_node = []
    for cfg, rows in configs.items():
        for r in rows:
            r2 = dict(r)
            r2["config"] = cfg
            per_node.append(r2)

    metadata = {
        "generated":       datetime.datetime.now().isoformat(timespec='seconds'),
        "csv_source":      os.path.abspath(csv_path),
        "total_configs":   len(configs),
        "total_nodes":     sum(len(v) for v in configs.values()),
        "unique_nodes":    len(set(r["node"] for rows in configs.values() for r in rows)),
    }

    # Inject data into HTML template
    html = (HTML_TEMPLATE
            .replace("__SUMMARY__",   json.dumps(summary, indent=2))
            .replace("__PER_NODE__",  json.dumps(per_node, indent=2))
            .replace("__METADATA__",  json.dumps(metadata, indent=2))
            .replace("__TOTALNODES__", str(metadata["unique_nodes"]))
            .replace("__TOTALCFG__",   str(metadata["total_configs"])))

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"[OK] Report generated: {os.path.abspath(out_path)}")
    print(f"     Open in browser:   file:///{os.path.abspath(out_path).replace(os.sep, '/')}")
    print()
    print(f"     Configs:    {metadata['total_configs']}")
    print(f"     Node rows:  {metadata['total_nodes']}")
    print(f"     Unique nodes: {metadata['unique_nodes']}")


if __name__ == "__main__":
    main()
