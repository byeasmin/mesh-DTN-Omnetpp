#!/usr/bin/env python3
"""
dtn_simulate.py  —  Standalone DTN Simulation (mirrors OMNeT++ logic)
=====================================================================
Runs all 3 routing algorithms and prints comparison results.
No OMNeT++ needed — pure Python.

Run:  python3 dtn_simulate.py
"""

import random
import math
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from typing import List, Dict, Set, Optional, Tuple

random.seed()   # different seed every run

# ================================================================
#  CONFIGURATION
# ================================================================
SIM_TIME      = 200.0    # seconds
AREA_W        = 600.0    # metres
AREA_H        = 400.0    # metres
TX_RANGE      = 180.0    # metres
N_MOBILE      = 15
N_DRONE       = 2
TOTAL_NODES   = N_MOBILE + N_DRONE
GEN_INTERVAL  = 8.0      # avg seconds between message generation
BEACON_INT    = 4.0      # beacon interval
DRONE_SPEED   = 15.0     # m/s
SPRAY_L       = 6        # SprayAndWait initial copies
BUFFER_SIZE   = 35       # mobile buffer
DRONE_BUFFER  = 80       # drone buffer
MAX_HOPS      = 20
BASE_TTL      = 250
EMERGENCY_P   = 0.20     # probability of emergency message

# ================================================================
#  DATA STRUCTURES
# ================================================================
@dataclass
class Packet:
    msg_id:      int
    src:         int
    dst:         int
    created:     float
    ttl:         int        = BASE_TTL
    hops:        int        = 0
    priority:    int        = 1
    emergency:   bool       = False
    spray_copies: int       = SPRAY_L

    def expired(self):
        return self.ttl <= 0 or self.hops >= MAX_HOPS

    def clone(self):
        p = Packet(self.msg_id, self.src, self.dst, self.created,
                   self.ttl, self.hops, self.priority,
                   self.emergency, self.spray_copies)
        return p

@dataclass
class Stats:
    generated:  int   = 0
    delivered:  int   = 0
    dropped:    int   = 0
    stored:     int   = 0
    total_delay: float = 0.0
    total_hops:  float = 0.0

    def pdr(self):
        return 100.0 * self.delivered / self.generated if self.generated else 0.0
    def avg_delay(self):
        return self.total_delay / self.delivered if self.delivered else 0.0
    def avg_hops(self):
        return self.total_hops / self.delivered if self.delivered else 0.0


# Global counters for correct network-wide PDR
class GlobalStats:
    generated: int  = 0
    delivered: int  = 0

    @classmethod
    def reset(cls):
        cls.generated = 0
        cls.delivered = 0

    @classmethod
    def pdr(cls):
        return 100.0 * cls.delivered / cls.generated if cls.generated else 0.0

# ================================================================
#  NODE
# ================================================================
class Node:
    def __init__(self, nid, is_drone=False):
        self.nid      = nid
        self.is_drone = is_drone
        self.battery  = 15000 if is_drone else 3000

        # Position
        if is_drone:
            self.x = random.uniform(50, AREA_W - 50)
            self.y = random.uniform(50, AREA_H - 50)
            self.tx = random.uniform(50, AREA_W - 50)
            self.ty = random.uniform(50, AREA_H - 50)
        else:
            col = nid % 5
            row = nid // 5
            self.x = 80  + col * 130 + random.gauss(0, 5)
            self.y = 100 + row * 130 + random.gauss(0, 5)

        self.buffer:   List[Packet]  = []
        self.seen_ids: Set[int]      = set()
        self.stats     = Stats()

        # Timers
        self.next_gen    = random.uniform(1, 6)
        self.next_beacon = random.uniform(0.5, 2)
        self.next_flush  = random.uniform(8, 18) if not is_drone else random.uniform(4, 8)

    def dist(self, other):
        return math.sqrt((self.x-other.x)**2 + (self.y-other.y)**2)

    def in_range(self, other):
        return self.dist(other) <= TX_RANGE

    def move_drone(self, dt):
        if not self.is_drone:
            return
        dx = self.tx - self.x
        dy = self.ty - self.y
        d  = math.sqrt(dx*dx + dy*dy)
        step = DRONE_SPEED * dt
        if d <= step:
            self.x = self.tx
            self.y = self.ty
            # Pick new waypoint
            self.tx = random.uniform(30, AREA_W - 30)
            self.ty = random.uniform(30, AREA_H - 30)
        else:
            self.x += (dx / d) * step
            self.y += (dy / d) * step

    def seen(self, mid):
        return mid in self.seen_ids

    def mark_seen(self, mid):
        # FIX: Do NOT truncate seen_ids — consistent with OMNeT++ code
        # where seenIds are "never cleared" to prevent duplicate processing
        self.seen_ids.add(mid)

    def store(self, pkt):
        buf_max = DRONE_BUFFER if self.is_drone else BUFFER_SIZE
        if len(self.buffer) >= buf_max:
            # Evict lowest priority + oldest
            self.buffer.sort(key=lambda p: (p.priority, p.created))
            evicted = self.buffer.pop(0)
            self.stats.dropped += 1
        self.buffer.append(pkt)
        self.stats.stored += 1

    def drain(self, cost):
        self.battery = max(0, self.battery - cost)

# ================================================================
#  SIMULATOR
# ================================================================
class Simulator:
    def __init__(self, mode, seed=None):
        self.mode = mode
        if seed is not None:
            random.seed(seed)
        else:
            random.seed()

        self.nodes: List[Node] = []
        for i in range(N_MOBILE):
            self.nodes.append(Node(i, is_drone=False))
        for i in range(N_DRONE):
            self.nodes.append(Node(N_MOBILE + i, is_drone=True))

        self.msg_counter = 0
        self.time = 0.0
        self.dt   = 0.5    # simulation tick

        # FIX: Reset global stats for each simulation run
        GlobalStats.reset()

    def run(self):
        while self.time < SIM_TIME:
            self._tick()
            self.time += self.dt

        # Collect global stats
        total = Stats()
        for n in self.nodes:
            total.generated  += n.stats.generated
            total.delivered  += n.stats.delivered
            total.dropped    += n.stats.dropped
            total.stored     += n.stats.stored
            total.total_delay += n.stats.total_delay
            total.total_hops  += n.stats.total_hops
        return total

    def _tick(self):
        # Move drones
        for n in self.nodes:
            n.move_drone(self.dt)

        # Per-node timers
        for n in self.nodes:
            if n.battery <= 0:
                continue

            # Generate message
            if self.time >= n.next_gen:
                self._generate(n)
                interval = GEN_INTERVAL + random.gauss(0, 1.5)
                n.next_gen = self.time + max(1.0, interval)

            # Beacon / exchange with neighbours
            if self.time >= n.next_beacon:
                self._exchange(n)
                bi = (2.0 if n.is_drone else 4.0) + random.uniform(-0.5, 0.5)
                n.next_beacon = self.time + bi

            # Flush store
            if self.time >= n.next_flush:
                self._flush(n)
                fi = (5.0 if n.is_drone else 14.0) + random.uniform(-1, 2)
                n.next_flush = self.time + fi

        # Age TTL every tick
        for n in self.nodes:
            for pkt in n.buffer[:]:
                pkt.ttl -= int(self.dt)
                if pkt.ttl <= 0:
                    n.buffer.remove(pkt)
                    n.stats.dropped += 1

    def _generate(self, src: Node):
        if src.battery < 10:
            return
        dst_id = random.randint(0, TOTAL_NODES - 1)
        while dst_id == src.nid:
            dst_id = random.randint(0, TOTAL_NODES - 1)

        self.msg_counter += 1
        uid = self.msg_counter * 10000 + src.nid * 100 + int(self.time * 13) % 97

        pkt = Packet(uid, src.nid, dst_id, self.time,
                     ttl = BASE_TTL + random.randint(0, 150),
                     spray_copies = SPRAY_L)

        if random.random() < EMERGENCY_P:
            pkt.emergency = True
            pkt.priority  = 3
        else:
            pkt.priority  = random.randint(1, 2)

        src.stats.generated += 1
        GlobalStats.generated += 1   # FIX: track global generated
        src.mark_seen(uid)
        src.drain(1.5)

        # Route
        self._route(src, pkt)

    def _route(self, src: Node, pkt: Packet, from_flush=False):
        neighbours = [n for n in self.nodes
                      if n.nid != src.nid and src.in_range(n) and n.battery > 0]

        if self.mode == 0:
            self._epidemic(src, pkt, neighbours)
        elif self.mode == 1:
            self._spray_and_wait(src, pkt, neighbours)
        elif self.mode == 2:
            self._drone_assisted(src, pkt, neighbours)

    def _deliver(self, dst: Node, pkt: Packet):
        if not dst.seen(pkt.msg_id):
            dst.mark_seen(pkt.msg_id)
            dst.stats.delivered    += 1
            GlobalStats.delivered  += 1   # FIX: track global delivered
            dst.stats.total_delay  += self.time - pkt.created
            dst.stats.total_hops   += pkt.hops

    def _receive(self, dst: Node, pkt: Packet):
        """dst receives a copy of pkt — check delivery or relay."""
        if dst.seen(pkt.msg_id):
            return
        dst.mark_seen(pkt.msg_id)
        dst.drain(0.2)

        if pkt.dst == dst.nid:
            dst.stats.delivered   += 1
            GlobalStats.delivered += 1   # FIX: track global delivered
            dst.stats.total_delay += self.time - pkt.created
            dst.stats.total_hops  += pkt.hops
            return

        if pkt.expired():
            dst.stats.dropped += 1
            return

        relay = pkt.clone()
        relay.hops += 1
        relay.ttl  -= 1
        dst.store(relay)

    # ---- Epidemic ----
    def _epidemic(self, src, pkt, neighbours):
        if not neighbours:
            src.store(pkt)
            return
        for nb in neighbours:
            c = pkt.clone()
            self._receive(nb, c)
        src.drain(0.3 * len(neighbours))
        src.store(pkt.clone())

    # ---- Spray-and-Wait ----
    def _spray_and_wait(self, src, pkt, neighbours):
        copies = pkt.spray_copies
        if copies <= 1 or not neighbours:
            src.store(pkt)
            return
        give = copies // 2
        keep = copies - give
        pkt.spray_copies = keep
        src.store(pkt)

        nb = random.choice(neighbours)
        c  = pkt.clone()
        c.spray_copies = give
        c.hops += 1
        self._receive(nb, c)
        src.drain(0.2)

    # ---- Drone-Assisted ----
    def _drone_assisted(self, src, pkt, neighbours):
        if not neighbours:
            src.store(pkt)
            return

        if src.is_drone:
            for nb in neighbours:
                c = pkt.clone(); c.hops += 1
                self._receive(nb, c)
            src.drain(0.4 * len(neighbours))
            src.store(pkt.clone())
        elif pkt.emergency:
            for nb in neighbours:
                c = pkt.clone(); c.hops += 1
                self._receive(nb, c)
            src.drain(0.5 * len(neighbours))
        else:
            sprays = max(1, len(neighbours) // 2)
            for nb in neighbours[:sprays]:
                c = pkt.clone(); c.hops += 1
                self._receive(nb, c)
            src.drain(0.3 * sprays)
            src.store(pkt.clone())

    def _exchange(self, src: Node):
        """Beacon: forward best buffered msg to each neighbour."""
        if not src.buffer:
            return
        neighbours = [n for n in self.nodes
                      if n.nid != src.nid and src.in_range(n)]
        if not neighbours:
            return
        # Find highest priority packet
        best = max(src.buffer, key=lambda p: (p.priority, -p.created))
        for nb in neighbours:
            c = best.clone(); c.hops += 1
            self._receive(nb, c)
        src.drain(0.3)

    def _flush(self, src: Node):
        """Periodic flush: send all buffered msgs to random neighbour."""
        if not src.buffer:
            return
        neighbours = [n for n in self.nodes
                      if n.nid != src.nid and src.in_range(n)]
        if not neighbours:
            return
        src.buffer.sort(key=lambda p: -p.priority)
        for pkt in src.buffer:
            if pkt.ttl > 0:
                nb = random.choice(neighbours)
                c  = pkt.clone(); c.hops += 1
                self._receive(nb, c)
        src.buffer.clear()
        src.drain(0.1)

# ================================================================
#  MAIN
# ================================================================
def run_config(name, mode, runs=3):
    results = []
    global_pdrs = []
    for r in range(runs):
        sim = Simulator(mode)
        stats = sim.run()
        results.append(stats)
        global_pdrs.append(GlobalStats.pdr())
    # Average across runs
    avg_pdr   = sum(global_pdrs) / runs   # FIX: use global PDR
    avg_delay = sum(s.avg_delay() for s in results) / runs
    avg_hops  = sum(s.avg_hops()  for s in results) / runs
    tot_drop  = sum(s.dropped     for s in results) // runs
    tot_gen   = sum(s.generated   for s in results) // runs
    tot_dlv   = sum(s.delivered   for s in results) // runs
    return avg_pdr, avg_delay, avg_hops, tot_drop, tot_gen, tot_dlv

if __name__ == '__main__':
    RUNS = 3
    print("\n" + "="*74)
    print("  DTN MESH SIMULATION — PYTHON RESULTS  (3 runs averaged)")
    print("="*74)
    print(f"  {'Config':<20} {'PDR%':>7} {'AvgDelay':>10} {'AvgHops':>9} "
          f"{'Gen':>7} {'Dlv':>7} {'Drop':>7}")
    print("-"*74)

    configs = [
        ("Epidemic",      0),
        ("SprayAndWait",  1),
        ("DroneAssisted", 2),
    ]

    for name, mode in configs:
        pdr, delay, hops, drop, gen, dlv = run_config(name, mode, RUNS)
        print(f"  {name:<20} {pdr:>6.1f}% {delay:>9.3f}s {hops:>8.2f} "
              f"{gen:>7} {dlv:>7} {drop:>7}")

    print("="*74)
    print()
    print("  Interpretation:")
    print("  • Epidemic      → Highest PDR, most battery drain (flooding)")
    print("  • SprayAndWait  → Lower PDR, saves battery (limited copies)")
    print("  • DroneAssisted → Best balance when drones are mobile relays")
    print()
    print("  Note: Results vary each run (random mobility + message timing).")
    print("  Run multiple times to see variance — this is expected in DTNs.")
    print()
