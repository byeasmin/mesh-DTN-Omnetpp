#!/usr/bin/env python3
"""
analyze_results.py
==================
Parse OMNeT++ scalar result files (.sca) and print a
per-algorithm comparison table.

Usage:
    python3 analyze_results.py results/

The script reads all .sca files found under the given directory
and computes per-config averages for:
  • PDR (Packet Delivery Ratio)
  • Average end-to-end delay
  • Average hop count
  • Total dropped packets
  • Remaining battery (average across nodes)
"""

import os
import sys
import glob
import re
from collections import defaultdict

# ----------------------------------------------------------------
def parse_sca(filepath):
    """Return list of (run_attr_dict, scalar_dict) from a .sca file."""
    runs = []
    current_attrs = {}
    current_scalars = {}

    with open(filepath, 'r') as f:
        for line in f:
            line = line.strip()
            if line.startswith('run '):
                if current_scalars:
                    runs.append((dict(current_attrs), dict(current_scalars)))
                current_attrs = {'runId': line.split()[1]}
                current_scalars = {}

            elif line.startswith('attr '):
                parts = line.split(None, 2)
                if len(parts) == 3:
                    current_attrs[parts[1]] = parts[2].strip('"')

            elif line.startswith('scalar '):
                # scalar <module> <name> <value>
                parts = line.split(None, 3)
                if len(parts) == 4:
                    module = parts[1]
                    name   = parts[2]
                    try:
                        value = float(parts[3])
                    except ValueError:
                        continue
                    key = (module, name)
                    current_scalars[key] = value

    if current_scalars:
        runs.append((dict(current_attrs), dict(current_scalars)))

    return runs

# ----------------------------------------------------------------
def collect_results(results_dir):
    """Walk results_dir, parse all .sca files."""
    sca_files = glob.glob(os.path.join(results_dir, '**', '*.sca'), recursive=True)
    if not sca_files:
        sca_files = glob.glob(os.path.join(results_dir, '*.sca'))

    all_runs = []
    for f in sca_files:
        all_runs.extend(parse_sca(f))

    return all_runs

# ----------------------------------------------------------------
def extract_config(attrs):
    """Best-effort config name from run attributes."""
    config = attrs.get('configname', attrs.get('config', 'Unknown'))
    return config

# ----------------------------------------------------------------
def summarise(all_runs):
    """
    For each config, average these metrics across all nodes & repetitions:
      PDR_%, avgDelay_s, avgHops, dropped, batteryLeft
    """
    # config -> metric -> list of values
    data = defaultdict(lambda: defaultdict(list))

    metrics = ['PDR_%', 'avgDelay_s', 'avgHops', 'dropped', 'batteryLeft', 'delivered', 'generated']

    for attrs, scalars in all_runs:
        cfg = extract_config(attrs)
        for (module, name), value in scalars.items():
            if name in metrics:
                data[cfg][name].append(value)

    return data

# ----------------------------------------------------------------
def avg(lst):
    return sum(lst) / len(lst) if lst else 0.0

def pct(lst):
    return avg(lst)

# ----------------------------------------------------------------
def print_table(data):
    configs = sorted(data.keys())

    print("\n" + "="*72)
    print("  DTN SIMULATION RESULTS COMPARISON")
    print("="*72)
    print(f"  {'Config':<20} {'PDR%':>8} {'AvgDelay':>10} {'AvgHops':>9} {'Dropped':>9} {'AvgBatt':>9}")
    print("-"*72)

    for cfg in configs:
        d = data[cfg]
        pdr     = avg(d.get('PDR_%',       [0]))
        delay   = avg(d.get('avgDelay_s',  [0]))
        hops    = avg(d.get('avgHops',     [0]))
        dropped = sum(d.get('dropped',     [0]))
        batt    = avg(d.get('batteryLeft', [0]))

        print(f"  {cfg:<20} {pdr:>7.1f}% {delay:>9.3f}s {hops:>8.2f} {dropped:>9} {batt:>9.0f}")

    print("="*72)
    print()

    # Summary interpretation
    if configs:
        best_pdr = max(configs, key=lambda c: avg(data[c].get('PDR_%', [0])))
        best_delay = min(configs, key=lambda c: avg(data[c].get('avgDelay_s', [0])) or 9999)
        print(f"  Best PDR      : {best_pdr}")
        print(f"  Lowest Delay  : {best_delay}")
        print()

# ----------------------------------------------------------------
def main():
    results_dir = sys.argv[1] if len(sys.argv) > 1 else 'results'

    if not os.path.isdir(results_dir):
        print(f"[ERROR] Directory not found: {results_dir}")
        print("Usage: python3 analyze_results.py <results_directory>")
        sys.exit(1)

    print(f"[INFO] Reading results from: {os.path.abspath(results_dir)}")
    all_runs = collect_results(results_dir)

    if not all_runs:
        print("[WARN] No .sca files found. Run the simulation first.")
        sys.exit(0) 

    print(f"[INFO] Found {len(all_runs)} run(s)")
    data = summarise(all_runs)
    print_table(data)

if __name__ == '__main__':
    main()
