#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================
  analyze_results.py  —  DTN Results Analyzer (REAL DATA)
================================================================
Reads the per-node CSV produced by `dtn_simulate.py` (and optionally
OMNeT++ .sca files when present) and prints a comparison table.

Two input sources are supported:
  1. results/dtn_results.csv  (preferred — produced by dtn_simulate.py)
  2. results/*.sca            (OMNeT++ raw scalar files, if available)

Works on Windows / Linux / macOS.  Uses only the standard library.

Usage (Windows):
    python analyze_results.py                  # default: results/dtn_results.csv
    python analyze_results.py results/         # scan a folder
    python analyze_results.py my.csv           # specific CSV file
================================================================
"""

import os
import sys
import csv
import glob
import re
from collections import defaultdict


# ================================================================
#  CSV PARSER  (reads dtn_simulate.py output)
# ================================================================
def parse_csv(path):
    """
    Returns:
        configs: dict config_name -> list of node rows (dicts)
    """
    configs = defaultdict(list)
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            cfg = row["config"]
            configs[cfg].append({
                "node":         row["node"],
                "type":         row["type"],
                "scenario":     row.get("scenario", ""),
                "generated":    int(row["generated"]),
                "emergency_gen":int(row["emergencyGen"]),
                "normal_gen":   int(row["normalGen"]),
                "delivered":    int(row["delivered"]),
                "emergency_del":int(row["emergencyDel"]),
                "normal_del":   int(row["normalDel"]),
                "dropped":      int(row["dropped"]),
                "stored":       int(row["stored"]),
                "pdr":          float(row["pdr"]),
                "emergency_pdr":float(row["emergencyPdr"]),
                "avg_delay":    float(row["avgDelay"]),
                "avg_hops":     float(row["avgHops"]),
                "battery":      float(row["battery"]),
                "altitude":     int(row["altitude"]),
                "coverage":     int(row["coverageRadius"]),
            })
    return dict(configs)


# ================================================================
#  SCA PARSER  (reads OMNeT++ .sca files — optional source)
# ================================================================
def parse_sca_file(path):
    """Returns: list of (run_attrs, scalar_dict) tuples."""
    runs = []
    current_attrs = {}
    current_scalars = {}

    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line.startswith("run "):
                if current_scalars:
                    runs.append((dict(current_attrs), dict(current_scalars)))
                current_attrs = {"runId": line.split()[1]}
                current_scalars = {}
            elif line.startswith("attr "):
                parts = line.split(None, 2)
                if len(parts) == 3:
                    current_attrs[parts[1]] = parts[2].strip('"')
            elif line.startswith("scalar "):
                parts = line.split(None, 3)
                if len(parts) == 4:
                    module = parts[1]
                    name   = parts[2]
                    try:
                        value = float(parts[3])
                    except ValueError:
                        continue
                    current_scalars[(module, name)] = value

    if current_scalars:
        runs.append((dict(current_attrs), dict(current_scalars)))
    return runs


def collect_sca(results_dir):
    """Read all .sca files in folder, return dict config -> list of node rows."""
    sca_files = glob.glob(os.path.join(results_dir, "**", "*.sca"), recursive=True)
    if not sca_files:
        sca_files = glob.glob(os.path.join(results_dir, "*.sca"))

    all_runs = []
    for f in sca_files:
        all_runs.extend(parse_sca_file(f))

    # config -> (module, name) -> list of values
    cfg_data = defaultdict(lambda: defaultdict(list))
    for attrs, scalars in all_runs:
        cfg = attrs.get("configname", attrs.get("config", "Unknown"))
        for (module, name), value in scalars.items():
            cfg_data[cfg][(module, name)].append(value)

    # Aggregate per node
    result = {}
    for cfg, scalar_map in cfg_data.items():
        # Find unique node names
        nodes = set()
        for (module, _) in scalar_map.keys():
            node = module.split(".")[-1]
            nodes.add(node)
        rows = []
        for node in sorted(nodes):
            def avg(name):
                vals = []
                for (mod, n), v in scalar_map.items():
                    if mod.split(".")[-1] == node and n == name:
                        vals.append(v)
                return sum(vals) / len(vals) if vals else 0.0
            def total(name):
                vals = []
                for (mod, n), v in scalar_map.items():
                    if mod.split(".")[-1] == node and n == name:
                        vals.append(v)
                return int(sum(vals) / len(vals)) if vals else 0
            rows.append({
                "node":         node,
                "type":         "drone" if node.startswith("drone") else "mobile",
                "scenario":     "",
                "generated":    total("generated"),
                "emergency_gen":total("emergencyGen"),
                "normal_gen":   total("normalGen"),
                "delivered":    total("delivered"),
                "emergency_del":total("emergencyDel"),
                "normal_del":   total("normalDel"),
                "dropped":      total("dropped"),
                "stored":       total("stored"),
                "pdr":          avg("PDR_%"),
                "emergency_pdr":avg("emergencyPDR_%"),
                "avg_delay":    avg("avgDelay_s"),
                "avg_hops":     avg("avgHops"),
                "battery":      avg("batteryLeft"),
                "altitude":     int(avg("finalAltitude")) if avg("finalAltitude") == avg("finalAltitude") else 0,
                "coverage":     int(avg("coverageRadius_m")),
            })
        if rows:
            result[cfg] = rows
    return result


# ================================================================
#  AGGREGATION
# ================================================================
def aggregate(configs):
    """Per-config network-wide aggregate metrics."""
    summary = []
    for cfg_name, rows in configs.items():
        mobile = [r for r in rows if r["type"] == "mobile"]
        drones = [r for r in rows if r["type"] == "drone"]
        all_n  = rows

        tot_gen = sum(r["generated"] for r in all_n)
        tot_dlv = sum(r["delivered"] for r in all_n)
        tot_drop= sum(r["dropped"] for r in all_n)
        tot_emer_gen = sum(r["emergency_gen"] for r in all_n)
        tot_emer_del = sum(r["emergency_del"] for r in all_n)

        pdr = (100.0 * tot_dlv / tot_gen) if tot_gen else 0.0
        emer_pdr = (100.0 * tot_emer_del / tot_emer_gen) if tot_emer_gen else 0.0
        avg_delay = sum(r["avg_delay"] for r in all_n if r["avg_delay"] > 0) / max(1, sum(1 for r in all_n if r["avg_delay"] > 0))
        avg_hops  = sum(r["avg_hops"]  for r in all_n if r["avg_hops"]  > 0) / max(1, sum(1 for r in all_n if r["avg_hops"]  > 0))
        avg_batt  = sum(r["battery"]   for r in all_n) / len(all_n)

        summary.append({
            "config":        cfg_name,
            "pdr":           pdr,
            "emergency_pdr": emer_pdr,
            "avg_delay":     avg_delay,
            "avg_hops":      avg_hops,
            "total_gen":     tot_gen,
            "total_dlv":     tot_dlv,
            "total_drop":    tot_drop,
            "avg_battery":   avg_batt,
            "n_nodes":       len(all_n),
        })
    return summary


# ================================================================
#  PRINT TABLE
# ================================================================
def print_table(summary):
    print()
    print("=" * 102)
    print("  DTN SIMULATION RESULTS  —  Real Data Comparison")
    print("=" * 102)
    print(f"  {'Config':<26} {'PDR%':>7} {'Emer%':>7} {'Delay':>8} {'Hops':>6} "
          f"{'Gen':>6} {'Dlv':>6} {'Drop':>6} {'Batt':>8}")
    print("-" * 102)

    for s in summary:
        print(f"  {s['config']:<26} {s['pdr']:>6.1f}% {s['emergency_pdr']:>6.1f}% "
              f"{s['avg_delay']:>7.2f}s {s['avg_hops']:>5.2f} "
              f"{s['total_gen']:>6} {s['total_dlv']:>6} {s['total_drop']:>6} "
              f"{s['avg_battery']:>8.0f}")

    print("=" * 102)

    # Winners
    if summary:
        best_pdr   = max(summary, key=lambda x: x["pdr"])
        best_emer  = max(summary, key=lambda x: x["emergency_pdr"])
        best_delay = min(summary, key=lambda x: x["avg_delay"] or 9e9)
        best_batt  = max(summary, key=lambda x: x["avg_battery"])
        print()
        print(f"  Best PDR (overall)        : {best_pdr['config']}   ({best_pdr['pdr']:.1f}%)")
        print(f"  Best Emergency PDR        : {best_emer['config']}   ({best_emer['emergency_pdr']:.1f}%)")
        print(f"  Lowest Avg Delay          : {best_delay['config']}   ({best_delay['avg_delay']:.2f}s)")
        print(f"  Most Battery Remaining    : {best_batt['config']}   ({best_batt['avg_battery']:.0f})")
        print()


def print_per_node(configs):
    print()
    print("=" * 102)
    print("  PER-NODE BREAKDOWN  (mobile nodes only)")
    print("=" * 102)
    print(f"  {'Config':<26} {'Node':<8} {'Gen':>5} {'Dlv':>5} {'Drop':>5} "
          f"{'PDR%':>7} {'Delay':>8} {'Hops':>6} {'Batt':>8}")
    print("-" * 102)

    for cfg_name, rows in configs.items():
        mobile = [r for r in rows if r["type"] == "mobile"]
        for r in mobile:
            print(f"  {cfg_name:<26} {r['node']:<8} {r['generated']:>5} {r['delivered']:>5} "
                  f"{r['dropped']:>5} {r['pdr']:>6.1f}% {r['avg_delay']:>7.2f}s "
                  f"{r['avg_hops']:>5.2f} {r['battery']:>8.0f}")
        # Drones
        for r in [x for x in rows if x["type"] == "drone"]:
            print(f"  {cfg_name:<26} {r['node']+'*':<8} {r['generated']:>5} {r['delivered']:>5} "
                  f"{r['dropped']:>5} {r['pdr']:>6.1f}% {r['avg_delay']:>7.2f}s "
                  f"{r['avg_hops']:>5.2f} {r['battery']:>8.0f}")
        print("-" * 102)


# ================================================================
#  MAIN
# ================================================================
def main():
    target = sys.argv[1] if len(sys.argv) > 1 else os.path.join("results", "dtn_results.csv")

    print(f"[INFO] Reading results from: {os.path.abspath(target)}")

    configs = {}
    if os.path.isfile(target) and target.lower().endswith(".csv"):
        configs = parse_csv(target)
        print(f"[INFO] Loaded CSV: {sum(len(v) for v in configs.values())} node rows across {len(configs)} configs")
    elif os.path.isdir(target):
        # Try CSV first
        csv_path = os.path.join(target, "dtn_results.csv")
        if os.path.isfile(csv_path):
            configs = parse_csv(csv_path)
            print(f"[INFO] Loaded CSV: {sum(len(v) for v in configs.values())} node rows across {len(configs)} configs")
        # Then SCA (overrides if CSV missing)
        if not configs:
            print(f"[INFO] No CSV found, scanning for .sca files in {target}/")
            configs = collect_sca(target)
            print(f"[INFO] Loaded SCA: {sum(len(v) for v in configs.values())} node rows across {len(configs)} configs")
    else:
        print(f"[ERROR] Path not found: {target}")
        print("Usage: python analyze_results.py [results_folder_or_csv]")
        sys.exit(1)

    if not configs:
        print("[WARN] No results found.")
        print("       Run the simulator first:  python dtn_simulate.py")
        sys.exit(0)

    summary = aggregate(configs)
    print_table(summary)
    print_per_node(configs)


if __name__ == "__main__":
    main()
