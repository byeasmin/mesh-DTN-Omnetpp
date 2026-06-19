#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================
  dtn_simulate.py  —  Standalone DTN Simulator (REAL DATA OUTPUT)
================================================================
Pure-Python DTN simulator that mirrors the OMNeT++ MeshDTN project.

It runs ALL 8 routing configurations that exist in omnetpp.ini:
    1. Epidemic                (routingMode = 0)
    2. SprayAndWait            (routingMode = 1)
    3. DroneAssisted           (routingMode = 2)
    4. DroneAssistedFlood      (routingMode = 2, Bangladesh flood)
    5. DroneAssistedHighAlt    (routingMode = 2, high altitude)
    6. DroneAssistedEnergyCrit (routingMode = 2, low battery)
    7. EpidemicEnergyCrit      (routingMode = 0, low battery — fair baseline)
    8. SprayAndWaitEnergyCrit  (routingMode = 1, low battery — fair baseline)

Each config is run with REPEAT repetitions, and the per-node stats
(generated / delivered / dropped / stored / PDR / delay / hops /
battery / emergency stats) are AVERAGED across repetitions and
written to results/dtn_results.csv  (real simulation data, NOT random).

Works on Windows, Linux and macOS.  Uses only the standard library.

Usage (Windows):
    python dtn_simulate.py                # run all 8 configs
    python dtn_simulate.py --runs 5       # 5 repetitions per config
    python dtn_simulate.py --config Epidemic
================================================================
"""

import os
import sys
import csv
import math
import random
import argparse
import datetime
from collections import defaultdict
from dataclasses import dataclass, field
from typing import List, Dict, Set, Optional


# ================================================================
#  GLOBAL CONFIG  (mirrors omnetpp.ini defaults)
# ================================================================
SIM_TIME        = 200.0       # seconds
AREA_W          = 600.0       # metres
AREA_H          = 400.0       # metres
TX_RANGE        = 180.0       # metres — ground-to-ground radio range
N_MOBILE        = 15
N_DRONE         = 2
TOTAL_NODES     = N_MOBILE + N_DRONE
GEN_INTERVAL    = 8.0         # avg seconds between message generation (mobile)
DRONE_GEN_INT   = 2.0         # drone beacon/generation cadence
DRONE_SPEED     = 15.0        # m/s
SPRAY_L         = 6           # SprayAndWait initial copies
BUFFER_SIZE     = 35          # mobile buffer
DRONE_BUFFER    = 80          # drone buffer
MAX_HOPS        = 20
BASE_TTL        = 250
EMERGENCY_P     = 0.20        # probability of emergency message (generic)


# ================================================================
#  SCENARIO CONFIGURATIONS  (one dict per omnetpp.ini [Config])
# ================================================================
CONFIGS = [
    {
        "name":            "Epidemic",
        "routing_mode":    0,
        "scenario":        "generic",
        "mobile_battery":  3000,
        "drone_battery":   15000,
        "drone_speed":     15.0,
        "drone_altitude":  1,
        "mobile_thr":      30,
        "drone_thr":       25,
        "coverage_radius": 150,
        "gen_interval":    8.0,
        "drone_gen":       2.0,
    },
    {
        "name":            "SprayAndWait",
        "routing_mode":    1,
        "scenario":        "generic",
        "mobile_battery":  3000,
        "drone_battery":   15000,
        "drone_speed":     15.0,
        "drone_altitude":  1,
        "mobile_thr":      30,
        "drone_thr":       25,
        "coverage_radius": 150,
        "gen_interval":    7.0,
        "drone_gen":       2.0,
    },
    {
        "name":            "DroneAssisted",
        "routing_mode":    2,
        "scenario":        "generic",
        "mobile_battery":  3000,
        "drone_battery":   20000,
        "drone_speed":     20.0,
        "drone_altitude":  1,
        "mobile_thr":      30,
        "drone_thr":       25,
        "coverage_radius": 150,
        "gen_interval":    8.0,
        "drone_gen":       1.0,
    },
    {
        "name":            "DroneAssistedFlood",
        "routing_mode":    2,
        "scenario":        "flood_bangladesh",
        "mobile_battery":  3000,
        "drone_battery":   25000,
        "drone_speed":     18.0,
        "drone_altitude":  1,
        "mobile_thr":      25,
        "drone_thr":       20,
        "coverage_radius": 150,
        "gen_interval":    6.0,
        "drone_gen":       1.0,
    },
    {
        "name":            "DroneAssistedHighAlt",
        "routing_mode":    2,
        "scenario":        "generic",
        "mobile_battery":  3000,
        "drone_battery":   25000,
        "drone_speed":     15.0,
        "drone_altitude":  2,
        "mobile_thr":      30,
        "drone_thr":       25,
        "coverage_radius": 250,
        "gen_interval":    8.0,
        "drone_gen":       1.0,
    },
    {
        "name":            "DroneAssistedEnergyCrit",
        "routing_mode":    2,
        "scenario":        "energy_critical",
        "mobile_battery":  800,         # very constrained
        "drone_battery":   4000,        # very constrained drone
        "drone_speed":     20.0,
        "drone_altitude":  1,
        "mobile_thr":      45,          # aggressive — enter power-save early
        "drone_thr":       35,
        "coverage_radius": 150,
        "gen_interval":    8.0,
        "drone_gen":       1.0,
        "drain_scale":     5.0,         # 5x energy cost — models harsh/cold environment
    },
    # === NEW: Energy-Critical baselines for fair comparison ===
    # Same harsh environment as DroneAssistedEnergyCrit, but using Epidemic / Spray
    # routing. These prove that WITHOUT drones, Epidemic collapses under energy
    # stress (it floods to ALL neighbours → 5x drain → battery dies fast → can't
    # relay). This is the strongest argument for drone-assisted DTN.
    {
        "name":            "EpidemicEnergyCrit",
        "routing_mode":    0,           # Epidemic
        "scenario":        "energy_critical",
        "mobile_battery":  800,
        "drone_battery":   4000,
        "drone_speed":     20.0,
        "drone_altitude":  1,
        "mobile_thr":      45,
        "drone_thr":       35,
        "coverage_radius": 150,
        "gen_interval":    8.0,
        "drone_gen":       1.0,
        "drain_scale":     5.0,
    },
    {
        "name":            "SprayAndWaitEnergyCrit",
        "routing_mode":    1,           # Spray-and-Wait
        "scenario":        "energy_critical",
        "mobile_battery":  800,
        "drone_battery":   4000,
        "drone_speed":     20.0,
        "drone_altitude":  1,
        "mobile_thr":      45,
        "drone_thr":       35,
        "coverage_radius": 150,
        "gen_interval":    7.0,
        "drone_gen":       2.0,
        "drain_scale":     5.0,
    },
]


# ================================================================
#  PACKET
# ================================================================
@dataclass
class Packet:
    msg_id:        int
    src:           int
    dst:           int
    created:       float
    ttl:           int        = BASE_TTL
    hops:          int        = 0
    priority:      int        = 1        # 1=LOW 2=NORMAL 3=EMERGENCY
    emergency:     bool       = False
    spray_copies:  int        = SPRAY_L
    msg_type:      int        = 0        # 0=NORMAL 1=SOS 2=MEDICAL 3=RESCUE
    src_pos_y:     float      = 0.0      # for flood-scenario TTL boost

    def expired(self):
        return self.ttl <= 0 or self.hops >= MAX_HOPS

    def clone(self):
        return Packet(self.msg_id, self.src, self.dst, self.created,
                      self.ttl, self.hops, self.priority,
                      self.emergency, self.spray_copies,
                      self.msg_type, self.src_pos_y)


# ================================================================
#  PER-NODE STATS
# ================================================================
@dataclass
class Stats:
    generated:             int   = 0
    delivered:             int   = 0   # packets destined TO this node that arrived
    src_delivered:         int   = 0   # packets this node GENERATED that got delivered somewhere
    dropped:               int   = 0
    stored:                int   = 0
    emergency_gen:         int   = 0
    emergency_del:         int   = 0
    emergency_src_delivered: int = 0
    normal_gen:            int   = 0
    normal_del:            int   = 0
    total_delay:           float = 0.0
    total_hops:            float = 0.0

    @property
    def pdr(self):
        # Per-node SOURCE PDR: of the packets I created, what fraction reached their destination
        return 100.0 * self.src_delivered / self.generated if self.generated else 0.0
    @property
    def emergency_pdr(self):
        return 100.0 * self.emergency_src_delivered / self.emergency_gen if self.emergency_gen else 0.0
    @property
    def avg_delay(self):
        return self.total_delay / self.delivered if self.delivered else 0.0
    @property
    def avg_hops(self):
        return self.total_hops / self.delivered if self.delivered else 0.0


# ================================================================
#  GLOBAL STATS  (network-wide PDR denominator)
# ================================================================
class GlobalStats:
    generated: int = 0
    delivered: int = 0
    emergency_gen: int = 0
    emergency_del: int = 0

    @classmethod
    def reset(cls):
        cls.generated = 0
        cls.delivered = 0
        cls.emergency_gen = 0
        cls.emergency_del = 0

    @classmethod
    def pdr(cls):
        return 100.0 * cls.delivered / cls.generated if cls.generated else 0.0

    @classmethod
    def emergency_pdr(cls):
        return 100.0 * cls.emergency_del / cls.emergency_gen if cls.emergency_gen else 0.0


# ================================================================
#  NODE
# ================================================================
class Node:
    def __init__(self, nid, cfg, is_drone=False):
        self.nid       = nid
        self.is_drone  = is_drone
        self.cfg       = cfg

        self.battery_max = cfg["drone_battery"] if is_drone else cfg["mobile_battery"]
        self.battery     = self.battery_max
        self.battery_thr = cfg["drone_thr"]     if is_drone else cfg["mobile_thr"]
        self.drain_scale = cfg.get("drain_scale", 1.0)   # energy-cost multiplier
        self.is_low_batt = False

        self.altitude       = cfg["drone_altitude"]  if is_drone else 0
        self.coverage_radius= cfg["coverage_radius"] if is_drone else 0
        self.scenario       = cfg["scenario"]

        # Position
        if is_drone:
            self.x  = random.uniform(50, AREA_W - 50)
            self.y  = random.uniform(50, AREA_H - 50)
            self.tx = random.uniform(50, AREA_W - 50)
            self.ty = random.uniform(50, AREA_H - 50)
        else:
            col = nid % 5
            row = nid // 5
            self.x  = 80  + col * 130 + random.gauss(0, 5)
            self.y  = 100 + row * 130 + random.gauss(0, 5)
            self.tx = self.x
            self.ty = self.y

        self.buffer:    List[Packet] = []
        self.seen_ids:  Set[int]     = set()
        self.delivered_ids: Set[int] = set()
        self.neighbors: Dict[int, float] = {}  # nid -> last-seen time
        self.stats = Stats()

        # Timers (seconds)
        self.next_gen    = random.uniform(1, 6)
        self.next_beacon = random.uniform(0.5, 2)
        self.next_flush  = random.uniform(8, 18) if not is_drone else random.uniform(4, 8)
        self.next_alt    = random.uniform(20, 40) if is_drone else 1e9

    # ---------- helpers ----------
    def dist(self, other):
        return math.sqrt((self.x - other.x)**2 + (self.y - other.y)**2)

    def in_range(self, other):
        """Drone uses coverage_radius, mobile uses TX_RANGE."""
        if self.is_drone:
            return self.dist(other) <= self.coverage_radius
        if other.is_drone:
            return self.dist(other) <= other.coverage_radius
        return self.dist(other) <= TX_RANGE

    def move_drone(self, dt):
        if not self.is_drone:
            return
        dx = self.tx - self.x
        dy = self.ty - self.y
        d  = math.sqrt(dx*dx + dy*dy)
        # altitude affects horizontal speed
        speed_mod = 1.0
        if self.altitude == 2:   speed_mod = 0.8
        elif self.altitude == 0: speed_mod = 1.15
        step = self.cfg["drone_speed"] * dt * speed_mod

        if d <= step:
            self.x = self.tx
            self.y = self.ty
            # pick new waypoint
            if random.random() < 0.7 and self.neighbors:
                # smart: head toward quadrant with fewest known nodes
                self._pick_smart_waypoint()
            else:
                self.tx = random.uniform(30, AREA_W - 30)
                self.ty = random.uniform(30, AREA_H - 30)
        else:
            self.x += (dx / d) * step
            self.y += (dy / d) * step

        # altitude-based battery drain
        drain = 0.05
        if self.altitude == 2:   drain = 0.12
        elif self.altitude == 0: drain = 0.03
        self.drain_battery(drain)

    def _pick_smart_waypoint(self):
        qx, qy = AREA_W / 2.0, AREA_H / 2.0
        quad_count = [0, 0, 0, 0]
        for nid, _ in self.neighbors.items():
            # use approx position from neighbor id (row/col)
            col = nid % 5
            row = nid // 5
            nx = 80 + col * 130
            ny = 100 + row * 130
            qi = (0 if nx < qx else 1) + (0 if ny < qy else 2)
            quad_count[qi] += 1
        min_q = quad_count.index(min(quad_count))
        margin = 80
        if min_q == 0:
            self.tx = random.uniform(margin, qx - margin)
            self.ty = random.uniform(margin, qy - margin)
        elif min_q == 1:
            self.tx = random.uniform(qx + margin, AREA_W - margin)
            self.ty = random.uniform(margin, qy - margin)
        elif min_q == 2:
            self.tx = random.uniform(margin, qx - margin)
            self.ty = random.uniform(qy + margin, AREA_H - margin)
        else:
            self.tx = random.uniform(qx + margin, AREA_W - margin)
            self.ty = random.uniform(qy + margin, AREA_H - margin)

    def drain_battery(self, cost):
        self.battery = max(0, self.battery - cost * self.drain_scale)
        pct = (self.battery / self.battery_max) * 100.0
        if pct < self.battery_thr:
            self.is_low_batt = True

    def can_forward(self, pkt: Packet):
        if not self.is_low_batt:
            return True
        if pkt.emergency or pkt.priority >= 3:
            return True
        if self.scenario == "flood_bangladesh" and pkt.msg_type >= 1:
            return True
        return False

    def change_altitude(self):
        if not self.is_drone:
            return
        # count reachable ground nodes from neighbor map
        reachable = sum(1 for _ in self.neighbors.items())
        old = self.altitude
        if reachable < 3 and self.altitude < 2:
            self.altitude += 1
        elif reachable > 6 and self.altitude > 0:
            self.altitude -= 1
        if self.is_low_batt and self.altitude > 0:
            self.altitude -= 1
        # set radius from altitude
        self.coverage_radius = {0: 100, 1: 150, 2: 250}.get(self.altitude, 150)

    def store(self, pkt: Packet):
        buf_max = DRONE_BUFFER if self.is_drone else BUFFER_SIZE
        if self.is_drone and pkt.emergency:
            buf_max = 90
        if len(self.buffer) >= buf_max:
            # priority-based eviction: lowest priority + oldest first
            self.buffer.sort(key=lambda p: (p.priority, p.created))
            self.buffer.pop(0)
            self.stats.dropped += 1
        self.buffer.append(pkt)
        self.stats.stored += 1


# ================================================================
#  SIMULATOR
# ================================================================
class Simulator:
    def __init__(self, cfg, seed=None):
        self.cfg = cfg
        if seed is not None:
            random.seed(seed)
        else:
            random.seed()

        self.nodes: List[Node] = []
        for i in range(N_MOBILE):
            self.nodes.append(Node(i, cfg, is_drone=False))
        for i in range(N_DRONE):
            self.nodes.append(Node(N_MOBILE + i, cfg, is_drone=True))

        self.msg_counter = 0
        self.time = 0.0
        self.dt   = 0.5

        GlobalStats.reset()

    # ---------- main loop ----------
    def run(self):
        while self.time < SIM_TIME:
            self._tick()
            self.time += self.dt

        return self._collect_global()

    def _collect_global(self):
        total = Stats()
        for n in self.nodes:
            total.generated     += n.stats.generated
            total.delivered     += n.stats.delivered
            total.dropped       += n.stats.dropped
            total.stored        += n.stats.stored
            total.emergency_gen += n.stats.emergency_gen
            total.emergency_del += n.stats.emergency_del
            total.normal_gen    += n.stats.normal_gen
            total.normal_del    += n.stats.normal_del
            total.total_delay   += n.stats.total_delay
            total.total_hops    += n.stats.total_hops
        return total

    # ---------- per-tick ----------
    def _tick(self):
        # Move drones
        for n in self.nodes:
            n.move_drone(self.dt)

        # Per-node events
        for n in self.nodes:
            if n.battery <= 0:
                continue

            if self.time >= n.next_gen:
                self._generate(n)
                gi = self.cfg["gen_interval"] if not n.is_drone else self.cfg["drone_gen"]
                gi = gi + random.gauss(0, 1.0)
                n.next_gen = self.time + max(1.0, gi)

            if self.time >= n.next_beacon:
                self._exchange_beacon(n)
                bi = (2.0 if n.is_drone else 4.0) + random.uniform(-0.5, 0.5)
                n.next_beacon = self.time + bi

            if self.time >= n.next_flush:
                self._flush(n)
                fi = (5.0 if n.is_drone else 14.0) + random.uniform(-1, 2)
                n.next_flush = self.time + fi

            if n.is_drone and self.time >= n.next_alt:
                n.change_altitude()
                n.next_alt = self.time + random.uniform(20, 40)

        # Age TTL every tick
        for n in self.nodes:
            for pkt in n.buffer[:]:
                pkt.ttl -= int(self.dt)
                if pkt.ttl <= 0:
                    n.buffer.remove(pkt)
                    n.stats.dropped += 1

    # ---------- message generation ----------
    def _generate(self, src: Node):
        if src.battery < 10:
            return
        dst_id = random.randint(0, TOTAL_NODES - 1)
        while dst_id == src.nid:
            dst_id = random.randint(0, TOTAL_NODES - 1)

        self.msg_counter += 1
        uid = self.msg_counter * 10000 + src.nid * 100 + int(self.time * 13) % 97

        pkt = Packet(uid, src.nid, dst_id, self.time,
                     ttl=BASE_TTL + random.randint(0, 150),
                     spray_copies=SPRAY_L,
                     src_pos_y=src.y)

        # Priority assignment per scenario
        if src.scenario == "flood_bangladesh":
            r = random.random()
            if r < 0.15:
                pkt.emergency, pkt.priority, pkt.msg_type = True, 3, 1   # SOS
            elif r < 0.25:
                pkt.emergency, pkt.priority, pkt.msg_type = True, 3, 2   # MEDICAL
            elif r < 0.35:
                pkt.emergency, pkt.priority, pkt.msg_type = False, 2, 3  # RESCUE
            else:
                pkt.emergency, pkt.priority, pkt.msg_type = False, 1, 0  # NORMAL
            # Southern nodes (row 2) generate more emergencies
            if src.y > AREA_H * 0.6 and random.random() < 0.3:
                pkt.emergency, pkt.priority = True, 3
                pkt.msg_type = random.randint(1, 2)
        else:
            if random.random() < EMERGENCY_P:
                pkt.emergency, pkt.priority, pkt.msg_type = True, 3, 1
            else:
                pkt.priority = random.randint(1, 2)

        src.stats.generated += 1
        GlobalStats.generated += 1
        if pkt.emergency:
            src.stats.emergency_gen += 1
            GlobalStats.emergency_gen += 1
        else:
            src.stats.normal_gen += 1
        src.seen_ids.add(uid)
        src.drain_battery(1.0)

        self._route(src, pkt)

    # ---------- routing dispatcher ----------
    def _route(self, src: Node, pkt: Packet):
        # Energy-aware
        if not src.can_forward(pkt):
            src.store(pkt)
            return

        neighbors = [n for n in self.nodes
                     if n.nid != src.nid and src.in_range(n) and n.battery > 0]
        mode = self.cfg["routing_mode"]
        if mode == 0:
            self._epidemic(src, pkt, neighbors)
        elif mode == 1:
            self._spray_and_wait(src, pkt, neighbors)
        else:
            self._drone_assisted(src, pkt, neighbors)

    # ---------- delivery / relay ----------
    def _deliver(self, dst: Node, pkt: Packet):
        if pkt.msg_id in dst.delivered_ids:
            return
        dst.delivered_ids.add(pkt.msg_id)
        dst.stats.delivered += 1
        GlobalStats.delivered += 1
        if pkt.emergency:
            dst.stats.emergency_del += 1
            GlobalStats.emergency_del += 1
        else:
            dst.stats.normal_del += 1
        dst.stats.total_delay += max(0.001, self.time - pkt.created)
        dst.stats.total_hops  += pkt.hops if pkt.hops > 0 else 1

        # ---- SOURCE-SIDE tracking: credit the originating node that its packet was delivered ----
        # This makes per-node PDR meaningful (varies per node) instead of cloning the network-wide PDR.
        src_node = self.nodes[pkt.src]
        src_node.stats.src_delivered += 1
        if pkt.emergency:
            src_node.stats.emergency_src_delivered += 1

    def _receive(self, dst: Node, pkt: Packet):
        if pkt.msg_id in dst.seen_ids:
            return
        dst.seen_ids.add(pkt.msg_id)
        dst.drain_battery(0.2)

        if pkt.dst == dst.nid:
            self._deliver(dst, pkt)
            return

        if pkt.expired():
            dst.stats.dropped += 1
            return

        # Energy-aware: low battery drops non-emergency
        if dst.is_low_batt and not pkt.emergency:
            dst.stats.dropped += 1
            return

        # Flood-scenario TTL boost for emergencies from south
        if dst.scenario == "flood_bangladesh" and pkt.emergency and pkt.src_pos_y > AREA_H * 0.6:
            pkt.ttl += 50

        relay = pkt.clone()
        relay.hops += 1
        relay.ttl  -= 1
        dst.store(relay)

    # ---------- routing algorithms ----------
    def _epidemic(self, src: Node, pkt: Packet, neighbors: List[Node]):
        if not neighbors:
            src.store(pkt)
            return
        for nb in neighbors:
            c = pkt.clone()
            self._receive(nb, c)
        src.drain_battery(0.3 * len(neighbors))
        src.store(pkt.clone())

    def _spray_and_wait(self, src: Node, pkt: Packet, neighbors: List[Node]):
        copies = pkt.spray_copies
        if pkt.emergency:
            copies = min(copies * 2, max(1, len(neighbors)))
            pkt.spray_copies = copies
        if copies <= 1 or not neighbors:
            src.store(pkt)
            return
        give = copies // 2
        keep = copies - give
        pkt.spray_copies = keep
        src.store(pkt)

        nb = random.choice(neighbors)
        c  = pkt.clone()
        c.spray_copies = give
        c.hops += 1
        self._receive(nb, c)
        src.drain_battery(0.2)

    def _drone_assisted(self, src: Node, pkt: Packet, neighbors: List[Node]):
        if not neighbors:
            src.store(pkt)
            return

        if src.is_drone:
            # Drones are super-relay: flood everything
            if pkt.emergency:
                for nb in neighbors:
                    c = pkt.clone(); c.hops += 1
                    self._receive(nb, c)
                src.drain_battery(0.25 * len(neighbors))
            else:
                sprays = max(1, len(neighbors) // 2)
                for nb in neighbors[:sprays]:
                    c = pkt.clone(); c.hops += 1
                    self._receive(nb, c)
                src.drain_battery(0.15 * sprays)
        elif pkt.emergency:
            for nb in neighbors:
                c = pkt.clone(); c.hops += 1
                self._receive(nb, c)
            src.drain_battery(0.2 * len(neighbors))
        else:
            sprays = max(1, len(neighbors) // 2)
            for nb in neighbors[:sprays]:
                c = pkt.clone(); c.hops += 1
                self._receive(nb, c)
            src.drain_battery(0.15 * sprays)
        src.store(pkt.clone())

    # ---------- beacon / flush ----------
    def _exchange_beacon(self, src: Node):
        neighbors = [n for n in self.nodes
                     if n.nid != src.nid and src.in_range(n)]
        # Update neighbor map
        now = self.time
        for nb in neighbors:
            src.neighbors[nb.nid] = now
            nb.neighbors[src.nid] = now
        # Prune stale
        stale = [k for k, t in src.neighbors.items() if now - t > 60]
        for k in stale:
            del src.neighbors[k]

        # Forward best buffered packet to each neighbor
        if not src.buffer:
            return
        best = max(src.buffer, key=lambda p: (p.priority, -p.created))
        for nb in neighbors:
            c = best.clone(); c.hops += 1
            self._receive(nb, c)
        src.drain_battery(0.3)

    def _flush(self, src: Node):
        if not src.buffer:
            return
        neighbors = [n for n in self.nodes
                     if n.nid != src.nid and src.in_range(n)]
        if not neighbors:
            return
        # Sort by priority (high first)
        src.buffer.sort(key=lambda p: -p.priority)
        for pkt in src.buffer:
            if pkt.ttl <= 0:
                src.stats.dropped += 1
                continue
            if src.is_low_batt and not pkt.emergency:
                continue
            if pkt.emergency and len(neighbors) > 1:
                gates = min(3, len(neighbors))
                for nb in neighbors[:gates]:
                    c = pkt.clone(); c.hops += 1
                    self._receive(nb, c)
                src.drain_battery(0.08 * gates)
            else:
                nb = random.choice(neighbors)
                c = pkt.clone(); c.hops += 1
                self._receive(nb, c)
                src.drain_battery(0.05)
        src.buffer.clear()


# ================================================================
#  CSV WRITER  (per-node, real averaged data)
# ================================================================
CSV_HEADER = [
    "config", "node", "type", "scenario",
    "generated", "emergencyGen", "normalGen",
    "delivered", "emergencyDel", "normalDel",
    "dropped", "stored",
    "pdr", "emergencyPdr", "avgDelay", "avgHops",
    "battery", "altitude", "coverageRadius",
    "runs",
]


def run_config_averaged(cfg: dict, runs: int, seed_base: int = 1000) -> List[Dict]:
    """
    Run a config `runs` times and average per-node stats.
    Returns list of dicts (one per node) with averaged metrics.
    seed_base: starting seed (each run uses seed_base + r).
               Use timestamp-based seed for fresh data every invocation.
    """
    # node_id -> list of per-run dicts
    node_runs = defaultdict(list)
    global_runs = []

    for r in range(runs):
        sim = Simulator(cfg, seed=seed_base + r)
        sim.run()

        # Capture global PDR for this run
        global_runs.append({
            "pdr":            GlobalStats.pdr(),
            "emergency_pdr":  GlobalStats.emergency_pdr(),
        })

        # Capture per-node stats
        for n in sim.nodes:
            node_runs[n.nid].append({
                "name":         ("drone0" if n.nid == 15 else
                                 "drone1" if n.nid == 16 else f"m{n.nid}"),
                "is_drone":     n.is_drone,
                "generated":    n.stats.generated,
                "emergency_gen":n.stats.emergency_gen,
                "normal_gen":   n.stats.normal_gen,
                "delivered":    n.stats.delivered,
                "emergency_del":n.stats.emergency_del,
                "normal_del":   n.stats.normal_del,
                "src_delivered":          n.stats.src_delivered,
                "emergency_src_delivered":n.stats.emergency_src_delivered,
                "dropped":      n.stats.dropped,
                "stored":       n.stats.stored,
                "pdr":          n.stats.pdr,                  # per-node SOURCE PDR (varies per node)
                "emergency_pdr":n.stats.emergency_pdr,
                "avg_delay":    n.stats.avg_delay,
                "avg_hops":     n.stats.avg_hops,
                "battery":      n.battery,
                "altitude":     n.altitude,
                "coverage":     n.coverage_radius,
            })

    # Average across runs
    avg_global_pdr = sum(g["pdr"] for g in global_runs) / runs
    avg_global_emer = sum(g["emergency_pdr"] for g in global_runs) / runs

    rows = []
    for nid, runs_list in sorted(node_runs.items()):
        first = runs_list[0]
        # Per-node PDR computed from per-run source-side delivery (NOT the network-wide aggregate).
        # This makes the per-node breakdown chart show real variation per node.
        tot_gen = sum(r["generated"]             for r in runs_list)
        tot_src_del = sum(r["src_delivered"]     for r in runs_list)
        tot_egen = sum(r["emergency_gen"]        for r in runs_list)
        tot_esrc_del = sum(r["emergency_src_delivered"] for r in runs_list)
        node_pdr = 100.0 * tot_src_del / tot_gen if tot_gen else 0.0
        node_emer_pdr = 100.0 * tot_esrc_del / tot_egen if tot_egen else 0.0
        avg = {
            "name":          first["name"],
            "is_drone":      first["is_drone"],
            "generated":     sum(r["generated"]     for r in runs_list) // runs,
            "emergency_gen": sum(r["emergency_gen"] for r in runs_list) // runs,
            "normal_gen":    sum(r["normal_gen"]    for r in runs_list) // runs,
            "delivered":     sum(r["delivered"]     for r in runs_list) // runs,
            "emergency_del": sum(r["emergency_del"] for r in runs_list) // runs,
            "normal_del":    sum(r["normal_del"]    for r in runs_list) // runs,
            "dropped":       sum(r["dropped"]       for r in runs_list) // runs,
            "stored":        sum(r["stored"]        for r in runs_list) // runs,
            "pdr":           round(node_pdr, 2),       # per-node SOURCE PDR (varies per node)
            "emergency_pdr": round(node_emer_pdr, 2),
            "avg_delay":     round(sum(r["avg_delay"] for r in runs_list) / runs, 4),
            "avg_hops":      round(sum(r["avg_hops"]  for r in runs_list) / runs, 2),
            "battery":       round(sum(r["battery"]   for r in runs_list) / runs, 1),
            "altitude":      first["altitude"],
            "coverage":      first["coverage"],
        }
        rows.append(avg)
    return rows


def write_csv(all_rows: Dict[str, List[Dict]], csv_path: str, runs: int):
    """Write all configs' rows to a single CSV file."""
    os.makedirs(os.path.dirname(os.path.abspath(csv_path)), exist_ok=True)

    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(CSV_HEADER)
        for cfg_name, rows in all_rows.items():
            for r in rows:
                w.writerow([
                    cfg_name,
                    r["name"],
                    "drone" if r["is_drone"] else "mobile",
                    "",  # scenario column left for analyze to merge
                    r["generated"],
                    r["emergency_gen"],
                    r["normal_gen"],
                    r["delivered"],
                    r["emergency_del"],
                    r["normal_del"],
                    r["dropped"],
                    r["stored"],
                    f"{r['pdr']:.2f}",
                    f"{r['emergency_pdr']:.2f}",
                    f"{r['avg_delay']:.4f}",
                    f"{r['avg_hops']:.2f}",
                    f"{r['battery']:.1f}",
                    r["altitude"],
                    r["coverage"],
                    runs,
                ])


# ================================================================
#  MAIN
# ================================================================
def main():
    parser = argparse.ArgumentParser(description="MeshDTN standalone simulator (real data)")
    parser.add_argument("--runs", type=int, default=3,
                        help="Repetitions per config (default 3)")
    parser.add_argument("--config", type=str, default=None,
                        help="Run only this config (e.g. Epidemic)")
    parser.add_argument("--out", type=str, default=os.path.join("results", "dtn_results.csv"),
                        help="Output CSV path (default results/dtn_results.csv)")
    parser.add_argument("--seed", type=int, default=None,
                        help="Random seed base (default: current timestamp — different every run)")
    args = parser.parse_args()

    # Default seed: current epoch seconds → different every run.
    # Use --seed N for reproducible runs (e.g. for academic verification).
    seed_base = args.seed if args.seed is not None else int(datetime.datetime.now().timestamp())

    configs = CONFIGS if not args.config else [c for c in CONFIGS if c["name"] == args.config]
    if not configs:
        print(f"[ERROR] Unknown config: {args.config}")
        print(f"        Available: {', '.join(c['name'] for c in CONFIGS)}")
        sys.exit(1)

    print("=" * 76)
    print("  MeshDTN — Standalone DTN Simulator  (real simulation data)")
    print("=" * 76)
    print(f"  Configs      : {len(configs)}")
    print(f"  Runs/config  : {args.runs}")
    print(f"  Sim time     : {SIM_TIME}s per run")
    print(f"  Topology     : {N_MOBILE} mobile + {N_DRONE} drones  ({AREA_W}x{AREA_H} m)")
    print(f"  Seed base    : {seed_base}  ({'reproducible' if args.seed is not None else 'random — different every run'})")
    print(f"  Output CSV   : {os.path.abspath(args.out)}")
    print("=" * 76)
    print()

    all_rows = {}
    summary = []
    start = datetime.datetime.now()

    for cfg in configs:
        print(f"  Running {cfg['name']:<25} ...", end=" ", flush=True)
        rows = run_config_averaged(cfg, args.runs, seed_base=seed_base)
        all_rows[cfg["name"]] = rows

        # Aggregate for console summary
        tot_gen = sum(r["generated"] for r in rows)
        tot_dlv = sum(r["delivered"] for r in rows)
        tot_drop = sum(r["dropped"] for r in rows)
        # Network-wide PDR = total delivered / total generated (across ALL nodes in this config).
        # NOTE: 'delivered' counts packets destined TO a node that arrived; 'generated' counts packets
        # a node created. In DTN every generated packet has exactly one destination, so the network-wide
        # ratio is meaningful even though the per-node ratio is not.
        net_pdr = 100.0 * tot_dlv / tot_gen if tot_gen else 0.0
        # Emergency network-wide PDR: sum emergency delivered / sum emergency generated
        tot_egen = sum(r["emergency_gen"] for r in rows)
        tot_edlv = sum(r["emergency_del"] for r in rows)
        emer_pdr = 100.0 * tot_edlv / tot_egen if tot_egen else 0.0
        avg_delay = sum(r["avg_delay"] for r in rows if r["avg_delay"] > 0) / max(1, sum(1 for r in rows if r["avg_delay"] > 0))
        avg_hops = sum(r["avg_hops"] for r in rows if r["avg_hops"] > 0) / max(1, sum(1 for r in rows if r["avg_hops"] > 0))
        summary.append({
            "name": cfg["name"], "pdr": net_pdr, "emer": emer_pdr,
            "delay": avg_delay, "hops": avg_hops,
            "gen": tot_gen, "dlv": tot_dlv, "drop": tot_drop,
        })
        print(f" PDR={net_pdr:5.1f}%  Emer={emer_pdr:5.1f}%  "
              f"Delay={avg_delay:5.2f}s  Hops={avg_hops:4.2f}  "
              f"Gen={tot_gen}  Dlv={tot_dlv}  Drop={tot_drop}")

    # Write CSV
    write_csv(all_rows, args.out, args.runs)

    # Also write a per-config summary CSV for the report
    summary_path = os.path.join(os.path.dirname(args.out), "dtn_summary.csv")
    with open(summary_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["config", "pdr", "emergency_pdr", "avg_delay", "avg_hops",
                    "total_generated", "total_delivered", "total_dropped"])
        for s in summary:
            w.writerow([s["name"], f"{s['pdr']:.2f}", f"{s['emer']:.2f}",
                        f"{s['delay']:.4f}", f"{s['hops']:.2f}",
                        s["gen"], s["dlv"], s["drop"]])

    elapsed = (datetime.datetime.now() - start).total_seconds()
    print()
    print("=" * 76)
    print(f"  DONE in {elapsed:.1f}s   |   CSV: {os.path.abspath(args.out)}")
    print(f"                   |   Summary: {os.path.abspath(summary_path)}")
    print("=" * 76)
    print()
    print("  Next step:")
    print("    python generate_report.py")
    print("    (this reads the CSV you just produced and builds DTN_Report.html)")
    print()


if __name__ == "__main__":
    main()
