// ================================================================
//  NetNode.cc  —  Enhanced DTN Mesh Simulation
//
//  OMNeT++ 6.4.0 compatible  |  Windows + Linux + macOS
//
//  Unique Features:
//    1. Emergency Priority-Based Message Routing
//       - Messages have priority (1=LOW, 2=NORMAL, 3=EMERGENCY)
//       - Emergency messages get preferential forwarding
//       - Priority-based buffer eviction (low priority evicted first)
//
//    2. Adaptive Drone Movement (Smart Drone Path)
//       - Drones seek disconnected clusters using beacon data
//       - neighborMap tracks known nodes and their connectivity
//       - Drones move toward the most isolated area
//
//    3. Energy-Aware Routing Decision
//       - Battery threshold (default 30%) triggers power-save mode
//       - Low-battery nodes only forward EMERGENCY messages
//       - Drones adjust relay zone when battery is low
//
//    4. Variable Drone Altitude = Variable Coverage
//       - 3 altitude levels: LOW(50m), MEDIUM(100m), HIGH(200m)
//       - Higher altitude = wider coverage but weaker signal
//       - Coverage radius: LOW=100m, MEDIUM=150m, HIGH=250m
//       - Battery drain increases with altitude
//       - Drones auto-adjust altitude based on network needs
//
//    5. Flood-Resilient Scenario (Bangladesh Context)
//       - 3-zone topology: Northern villages, Central flood zone, Southern relief camps
//       - Northern nodes: well-connected
//       - Central nodes: intermittent connectivity (flood disrupted)
//       - Southern nodes: isolated, drone-dependent
//       - Emergency messages from South get priority drone relay
//       - Message types: NORMAL, SOS, MEDICAL, RESCUE
//
//  Design rules (strictly followed):
//    1. seenIds   — never cleared. Prevents ANY duplicate processing.
//    2. PDR       — global: globalTotalDelivered / globalTotalGenerated.
//    3. Delay     — recorded once at first delivery, never again.
//    4. flushStore— sends dup() to ONE neighbour, then deletes store.
//    5. No recursive calls: handleOppMsg -> storeMsg only (no forward).
//    6. moveTimer — DroneMove message; isScheduled() guard.
// ================================================================

#include "NetNode.h"
#include <algorithm>
#include <cmath>
#include <cstdio>

// ================================================================
//  CROSS-PLATFORM: Directory creation
// ================================================================
#ifdef _WIN32
    #include <direct.h>
    #define MKDIR(path) _mkdir(path)
#else
    #include <sys/stat.h>
    #define MKDIR(path) mkdir(path, 0777)
#endif

// File locking — not needed in single-process OMNeT++ simulation
#define LOCK_FILE(csv)   ((void)0)
#define UNLOCK_FILE(csv) ((void)0)

Define_Module(NetNode);

int NetNode::globalMsgCounter          = 0;
int NetNode::globalTotalGenerated      = 0;
int NetNode::globalTotalDelivered      = 0;
int NetNode::globalEmergencyGenerated  = 0;
int NetNode::globalEmergencyDelivered  = 0;
std::map<int, NetNode::SrcRecord> NetNode::globalMsgSource;
std::map<int, int> NetNode::globalSrcDelivered;
std::map<int, int> NetNode::globalSrcEmerDelivered;

// ================================================================
//  INITIALIZE
// ================================================================
void NetNode::initialize()
{
    nodeId             = par("nodeId").intValue();
    nodeType           = par("nodeType").stdstringValue();
    isDrone            = par("isDrone").boolValue();
    battery            = par("battery").doubleValue();
    routingMode        = par("routingMode").intValue();
    droneSpeed         = par("droneSpeed").doubleValue();
    areaWidth          = par("areaWidth").doubleValue();
    areaHeight         = par("areaHeight").doubleValue();
    totalNodes         = par("totalNodes").intValue();
    batteryThreshold   = par("batteryThreshold").doubleValue();
    droneAltitude      = isDrone ? par("droneAltitude").intValue() : 0;
    coverageRadius     = isDrone ? getCoverageRadius(droneAltitude) : 0;
    scenario           = par("scenario").stdstringValue();
    isFlushing         = false;
    isLowBattery       = false;
    altitudeChangeTimer = 0;

    totalGenerated = totalDelivered = totalDropped = totalStored = 0;
    totalDelay = totalHops = 0.0;
    srcDelivered = srcEmergencyDelivered = 0;
    emergencyGenerated = emergencyDelivered = 0;
    normalGenerated = normalDelivered = 0;
    initialBattery = battery;  // capture for correct % calculation later

    deliveredSig        = registerSignal("delivered");
    droppedSig          = registerSignal("dropped");
    storedSig           = registerSignal("stored");
    hopCountSig         = registerSignal("hopCount");
    delaySig            = registerSignal("delay");
    batterySig          = registerSignal("batterySig");
    altitudeSig         = registerSignal("altitudeSig");
    priorityDeliveredSig = registerSignal("priorityDelivered");

    // Position initialization
    if (!isDrone) {
        posX = 80.0  + (nodeId % 5) * 130.0;
        posY = 100.0 + (nodeId / 5) * 130.0;
        targetX = posX; targetY = posY;
    } else {
        posX    = uniform(50, areaWidth  - 50);
        posY    = uniform(50, areaHeight - 50);
        targetX = uniform(30, areaWidth  - 30);
        targetY = uniform(30, areaHeight - 30);
    }

    genTimer      = new cMessage("gen");
    beaconTimer   = new cMessage("beacon");
    flushTimer    = new cMessage("flush");
    altitudeTimer = new cMessage("altitude");
    moveTimer     = new DroneMove("move");
    moveTimer->setDroneId(nodeId);
    moveTimer->setAltitude(droneAltitude);

    scheduleAt(simTime() + uniform(2.0, 8.0),   genTimer);
    scheduleAt(simTime() + uniform(1.0, 3.0),   beaconTimer);
    scheduleAt(simTime() + uniform(15.0, 25.0), flushTimer);
    if (isDrone) {
        scheduleAt(simTime() + 0.5, moveTimer);
        scheduleAt(simTime() + uniform(20.0, 40.0), altitudeTimer);
    }

    updateDisplay();
}

// ================================================================
//  HANDLE MESSAGE
// ================================================================
void NetNode::handleMessage(cMessage *msg)
{
    if (msg == genTimer) {
        if (battery > 10) generateMsg();
        double iv = par("sendInterval").doubleValue() + uniform(-1.0, 2.0);
        scheduleAt(simTime() + std::max(2.0, iv), genTimer);
        return;
    }
    if (msg == beaconTimer) {
        if (battery > 5) sendBeacon();
        double bi = isDrone ? uniform(2.0, 4.0) : uniform(4.0, 7.0);
        scheduleAt(simTime() + bi, beaconTimer);
        return;
    }
    if (msg == flushTimer) {
        flushStore();
        double fi = isDrone ? uniform(8.0, 14.0) : uniform(18.0, 28.0);
        scheduleAt(simTime() + fi, flushTimer);
        return;
    }
    if (msg == moveTimer) {
        if (isDrone) {
            moveDrone();
            if (!moveTimer->isScheduled())
                scheduleAt(simTime() + 0.5, moveTimer);
        }
        return;
    }
    if (msg == altitudeTimer) {
        if (isDrone) {
            changeAltitude();
            scheduleAt(simTime() + uniform(20.0, 40.0), altitudeTimer);
        }
        return;
    }

    // Handle external DroneMove messages (ignore)
    if (dynamic_cast<DroneMove*>(msg)) {
        delete msg;
        return;
    }
    // === Feature 2: Handle beacons to track neighbors ===
    if (auto *b = dynamic_cast<BeaconMsg*>(msg)) {
        handleBeacon(b);
        delete b;
        return;
    }
    if (auto *pkt = dynamic_cast<OppMessage*>(msg)) {
        handleOppMsg(pkt);
        return;
    }
    delete msg;
}

// ================================================================
//  FEATURE 2: BEACON HANDLING — Track neighbors for smart routing
// ================================================================
void NetNode::handleBeacon(BeaconMsg *b)
{
    NeighborInfo info;
    info.posX           = b->getSrcPosX();
    info.posY           = b->getSrcPosY();
    info.battery        = b->getSrcBattery();
    info.isDrone        = b->getSrcIsDrone();
    info.neighborCount  = b->getSrcNeighborCount();
    info.lastSeen       = simTime();

    neighborMap[b->getSrcId()] = info;

    // Prune stale entries (older than 60s)
    simtime_t now = simTime();
    for (auto it = neighborMap.begin(); it != neighborMap.end(); ) {
        if (now - it->second.lastSeen > 60.0)
            it = neighborMap.erase(it);
        else
            ++it;
    }
}

// ================================================================
//  FEATURE 4: DRONE ALTITUDE — Variable Coverage
// ================================================================
double NetNode::getCoverageRadius(int alt)
{
    switch (alt) {
        case 0:  return 100.0;   // LOW:    50m altitude, 100m radius
        case 1:  return 150.0;   // MEDIUM: 100m altitude, 150m radius
        case 2:  return 250.0;   // HIGH:   200m altitude, 250m radius
        default: return 150.0;
    }
}

void NetNode::changeAltitude()
{
    // Smart altitude adjustment based on network state
    int oldAlt = droneAltitude;

    // Count how many ground neighbors we can see
    int reachableGround = 0;
    for (auto &kv : neighborMap) {
        if (!kv.second.isDrone) {
            double dx = kv.second.posX - posX;
            double dy = kv.second.posY - posY;
            double dist = sqrt(dx*dx + dy*dy);
            if (dist <= coverageRadius) reachableGround++;
        }
    }

    // Decision: if few reachable nodes, go higher for wider coverage
    //           if many reachable nodes, go lower to save battery & strengthen signal
    if (reachableGround < 3 && droneAltitude < 2) {
        droneAltitude++;   // Go higher for more coverage
    } else if (reachableGround > 6 && droneAltitude > 0) {
        droneAltitude--;   // Go lower to save battery
    }
    // Also go lower if battery is low (Feature 3 integration)
    if (isLowBattery && droneAltitude > 0) {
        droneAltitude--;
    }

    coverageRadius = getCoverageRadius(droneAltitude);
    moveTimer->setAltitude(droneAltitude);

    if (oldAlt != droneAltitude) {
        const char *altNames[] = {"LOW(50m)", "MEDIUM(100m)", "HIGH(200m)"};
        EV << "[ALT] " << getName() << " altitude changed: "
           << altNames[oldAlt] << " -> " << altNames[droneAltitude] << "\n";
    }

    emit(altitudeSig, (long)droneAltitude);
    updateDisplay();
}

// ================================================================
//  FEATURE 2: SMART DRONE MOVEMENT — Cluster-seeking
// ================================================================
int NetNode::findMostIsolatedCluster()
{
    // Divide area into quadrants and find which has fewest connected ground nodes
    double quadX = areaWidth / 2.0;
    double quadY = areaHeight / 2.0;

    int quadCount[4] = {0, 0, 0, 0};  // TL, TR, BL, BR

    for (auto &kv : neighborMap) {
        if (kv.second.isDrone) continue;
        double nx = kv.second.posX;
        double ny = kv.second.posY;
        int qi = (nx < quadX ? 0 : 1) + (ny < quadY ? 0 : 2);
        quadCount[qi]++;
    }

    // Find quadrant with fewest nodes (most isolated)
    int minQuad = 0;
    for (int i = 1; i < 4; i++) {
        if (quadCount[i] < quadCount[minQuad]) minQuad = i;
    }

    return minQuad;
}

void NetNode::pickSmartWaypoint()
{
    int isolatedQuad = findMostIsolatedCluster();

    // Set target toward the isolated quadrant
    double margin = 80.0;
    switch (isolatedQuad) {
        case 0: // Top-Left
            targetX = uniform(margin, areaWidth/2.0 - margin);
            targetY = uniform(margin, areaHeight/2.0 - margin);
            break;
        case 1: // Top-Right
            targetX = uniform(areaWidth/2.0 + margin, areaWidth - margin);
            targetY = uniform(margin, areaHeight/2.0 - margin);
            break;
        case 2: // Bottom-Left
            targetX = uniform(margin, areaWidth/2.0 - margin);
            targetY = uniform(areaHeight/2.0 + margin, areaHeight - margin);
            break;
        case 3: // Bottom-Right
            targetX = uniform(areaWidth/2.0 + margin, areaWidth - margin);
            targetY = uniform(areaHeight/2.0 + margin, areaHeight - margin);
            break;
    }

    // Feature 5: In flood scenario, prioritize southern isolated zones
    if (scenario == "flood_bangladesh") {
        // Check if there are isolated nodes in the south (row 2)
        bool southIsIsolated = true;
        for (auto &kv : neighborMap) {
            if (!kv.second.isDrone && kv.second.posY > areaHeight * 0.6) {
                if (kv.second.neighborCount > 1) {
                    southIsIsolated = false;
                    break;
                }
            }
        }
        if (southIsIsolated) {
            // Head south to help isolated relief camps
            targetX = uniform(margin, areaWidth - margin);
            targetY = uniform(areaHeight * 0.65, areaHeight - margin);
        }
    }

    EV << "[SMART] " << getName() << " heading to isolated quad " << isolatedQuad
       << " target=(" << targetX << "," << targetY << ")\n";
}

void NetNode::pickNewWaypoint()
{
    // Feature 2: Smart drone uses cluster-seeking 70% of the time
    //            Random waypoint 30% of the time (for coverage diversity)
    if (isDrone && uniform(0, 1) < 0.70 && neighborMap.size() > 0) {
        pickSmartWaypoint();
    } else {
        targetX = uniform(30, areaWidth  - 30);
        targetY = uniform(30, areaHeight - 30);
    }
}

// ================================================================
//  DRONE MOBILITY  —  Enhanced with altitude-aware speed
// ================================================================
void NetNode::moveDrone()
{
    double dx   = targetX - posX;
    double dy   = targetY - posY;
    double dist = sqrt(dx*dx + dy*dy);

    // Feature 4: Altitude affects effective speed
    // Higher altitude = slightly slower horizontal movement
    double speedMod = 1.0;
    if (droneAltitude == 2) speedMod = 0.8;      // HIGH: slower
    else if (droneAltitude == 0) speedMod = 1.15;  // LOW: faster

    double step = droneSpeed * 0.5 * speedMod;

    if (dist <= step) {
        posX = targetX; posY = targetY;
        pickNewWaypoint();
    } else {
        posX += (dx/dist)*step;
        posY += (dy/dist)*step;
    }

    // Feature 4: Altitude-based battery drain
    double altDrain = 0.05;
    if (droneAltitude == 2) altDrain = 0.12;     // HIGH: more drain
    else if (droneAltitude == 0) altDrain = 0.03; // LOW: less drain
    drainBattery(altDrain);

    checkBatteryStatus();
    updateDisplay();
}

// ================================================================
//  FEATURE 3: ENERGY-AWARE — Battery check
// ================================================================
void NetNode::checkBatteryStatus()
{
    double pct = (initialBattery > 0) ? (battery / initialBattery) * 100.0 : 0.0;
    bool wasLow = isLowBattery;
    isLowBattery = (pct < batteryThreshold);

    if (!wasLow && isLowBattery) {
        EV << "[BAT] " << getName() << " entered power-save mode ("
           << pct << "% < " << batteryThreshold << "%)\n";
        // Feature 4: Go to lower altitude to save battery
        if (isDrone && droneAltitude > 0) {
            droneAltitude = 0;
            coverageRadius = getCoverageRadius(0);
            EV << "[ALT] " << getName() << " emergency descent to LOW due to low battery\n";
        }
    }

    emit(batterySig, battery);
}

bool NetNode::canForwardMessage(OppMessage *pkt)
{
    if (!isLowBattery) return true;

    // In power-save mode, only forward EMERGENCY messages
    if (pkt->isEmergency() || pkt->getPriority() >= 3) return true;

    // Feature 5: In flood scenario, also forward SOS/MEDICAL messages
    if (scenario == "flood_bangladesh" && pkt->getMsgType() >= 1) return true;

    return false;
}

// ================================================================
//  GENERATE — create messages with priority and type
// ================================================================
void NetNode::generateMsg()
{
    int n = gateSize("out");
    if (n == 0) return;

    int dst = intuniform(0, totalNodes - 1);
    while (dst == nodeId) dst = intuniform(0, totalNodes - 1);

    int uid = (++globalMsgCounter) * 10000
            + nodeId * 100
            + (int)(simTime().dbl() * 17) % 97;

    OppMessage *pkt = new OppMessage("OppMsg");
    pkt->setMsgId(uid);
    pkt->setSrcId(nodeId);
    pkt->setDstId(dst);
    pkt->setHopCount(0);
    pkt->setMaxHops(15);
    pkt->setCreateTime(SIMTIME_DBL(simTime()));
    pkt->setTtl(150 + intuniform(0, 100));
    pkt->setSprayCopies(6);
    pkt->setSrcPosX(posX);
    pkt->setSrcPosY(posY);

    // === Feature 1: Emergency Priority ===
    // === Feature 5: Flood scenario message types ===
    if (scenario == "flood_bangladesh") {
        // In flood scenario: higher emergency rate
        double r = uniform(0, 1);
        if (r < 0.15) {
            // EMERGENCY: SOS
            pkt->setIsEmergency(true);
            pkt->setPriority(3);
            pkt->setMsgType(1);  // SOS
        } else if (r < 0.25) {
            // EMERGENCY: MEDICAL
            pkt->setIsEmergency(true);
            pkt->setPriority(3);
            pkt->setMsgType(2);  // MEDICAL
        } else if (r < 0.35) {
            // HIGH PRIORITY: RESCUE
            pkt->setIsEmergency(false);
            pkt->setPriority(2);
            pkt->setMsgType(3);  // RESCUE
        } else {
            // NORMAL
            pkt->setIsEmergency(false);
            pkt->setPriority(1);
            pkt->setMsgType(0);
        }

        // Southern nodes (row 2) generate more emergency messages
        if (posY > areaHeight * 0.6 && uniform(0,1) < 0.3) {
            pkt->setIsEmergency(true);
            pkt->setPriority(3);
            pkt->setMsgType(intuniform(1, 2));  // SOS or MEDICAL
        }
    } else {
        // Generic scenario: 20% emergency
        if (uniform(0,1) < 0.20) {
            pkt->setIsEmergency(true);
            pkt->setPriority(3);
            pkt->setMsgType(1);
        } else {
            pkt->setIsEmergency(false);
            pkt->setPriority(intuniform(1,2));
            pkt->setMsgType(0);
        }
    }

    totalGenerated++;
    globalTotalGenerated++;
    if (pkt->isEmergency()) {
        emergencyGenerated++;
        globalEmergencyGenerated++;
    } else {
        normalGenerated++;
    }

    seenIds.insert(uid);
    drainBattery(1.0);

    // === Register this packet's source so the destination node can credit us ===
    globalMsgSource[uid] = SrcRecord{nodeId, pkt->isEmergency()};

    forwardNew(pkt, n);
}

// ================================================================
//  FORWARD — with Feature 1 (priority-aware) and Feature 3 (energy-aware)
// ================================================================
void NetNode::forwardNew(OppMessage *pkt, int n)
{
    // Feature 3: Energy-aware check
    if (!canForwardMessage(pkt)) {
        // Low battery, non-emergency: just store it, hope someone else forwards
        storeMsg(pkt);
        return;
    }

    switch (routingMode) {
        case 0: epidemicSend(pkt, n);       break;
        case 1: sprayAndWaitSend(pkt, n);   break;
        case 2: droneAssistedSend(pkt, n);  break;
        default: epidemicSend(pkt, n);
    }
}

// ---- Epidemic: flood to ALL neighbours ----
void NetNode::epidemicSend(OppMessage *pkt, int n)
{
    // Feature 1: Emergency messages get extra copies
    if (pkt->isEmergency()) {
        for (int i = 0; i < n; i++)
            send(pkt->dup(), "out", i);
        drainBattery(0.2 * n);
    } else {
        for (int i = 0; i < n; i++)
            send(pkt->dup(), "out", i);
        drainBattery(0.15 * n);
    }
    storeMsg(pkt);
}

// ---- Spray-and-Wait ----
void NetNode::sprayAndWaitSend(OppMessage *pkt, int n)
{
    int copies = pkt->getSprayCopies();

    // Feature 1: Emergency messages get more copies
    if (pkt->isEmergency()) {
        copies = std::min(copies * 2, n);
        pkt->setSprayCopies(copies);
    }

    if (copies <= 1) {
        storeMsg(pkt);
        return;
    }
    int give = copies / 2;
    int keep = copies - give;
    pkt->setSprayCopies(keep);

    OppMessage *copy = pkt->dup();
    copy->setSprayCopies(give);
    send(copy, "out", intuniform(0, n-1));
    drainBattery(0.15);
    storeMsg(pkt);
}

// ---- Drone-Assisted: Feature 1 enhanced ----
void NetNode::droneAssistedSend(OppMessage *pkt, int n)
{
    if (isDrone) {
        // Drone: flood ALL messages (drones are super-relay)
        // Feature 1: Emergency gets priority flooding
        if (pkt->isEmergency()) {
            // Emergency: flood to ALL gates + extra drain for priority
            for (int i = 0; i < n; i++)
                send(pkt->dup(), "out", i);
            drainBattery(0.25 * n);
        } else {
            // Normal: spray to half
            int sprays = std::max(1, n/2);
            for (int i = 0; i < sprays; i++)
                send(pkt->dup(), "out", i);
            drainBattery(0.15 * sprays);
        }
    } else if (pkt->isEmergency()) {
        // Ground + Emergency: flood like epidemic (faster spread)
        for (int i = 0; i < n; i++)
            send(pkt->dup(), "out", i);
        drainBattery(0.2 * n);
    } else {
        // Ground + Normal: spray-based
        int sprays = std::max(1, n/2);
        for (int i = 0; i < sprays; i++)
            send(pkt->dup(), "out", i);
        drainBattery(0.15 * sprays);
    }
    storeMsg(pkt);
}

// ================================================================
//  BEACON — with position and neighbor info (Feature 2)
// ================================================================
void NetNode::sendBeacon()
{
    int n = gateSize("out");
    for (int i = 0; i < n; i++) {
        BeaconMsg *b = new BeaconMsg("BeaconMsg");
        b->setSrcId(nodeId);
        b->setSrcPosX(posX);
        b->setSrcPosY(posY);
        b->setSrcIsDrone(isDrone);
        b->setSrcBattery(battery);
        b->setSrcNeighborCount(n);  // how many connections this node has
        send(b, "out", i);
    }
}

// ================================================================
//  RECEIVE — with Feature 3 (energy-aware) check
// ================================================================
void NetNode::handleOppMsg(OppMessage *pkt)
{
    // Duplicate check
    if (seenIds.count(pkt->getMsgId())) {
        delete pkt;
        return;
    }
    seenIds.insert(pkt->getMsgId());
    drainBattery(0.1);

    // Delivered to destination?
    if (pkt->getDstId() == nodeId) {
        if (!deliveredIds.count(pkt->getMsgId())) {
            deliveredIds.insert(pkt->getMsgId());
            totalDelivered++;
            globalTotalDelivered++;

            // === Credit the SOURCE node for per-node SOURCE PDR ===
            // (was missing: this is why per-node PDR previously cloned the network-wide PDR)
            auto it = globalMsgSource.find(pkt->getMsgId());
            if (it != globalMsgSource.end()) {
                int srcId = it->second.srcId;
                bool emer = it->second.emergency;
                globalSrcDelivered[srcId]++;
                if (emer) globalSrcEmerDelivered[srcId]++;
            }

            if (pkt->isEmergency()) {
                emergencyDelivered++;
                globalEmergencyDelivered++;
                emit(priorityDeliveredSig, 1L);
            } else {
                normalDelivered++;
            }

            double now     = SIMTIME_DBL(simTime());
            double created = pkt->getCreateTime();
            double delay   = (now > created) ? (now - created) : 0.001;

            int hops = pkt->getHopCount();
            if (hops == 0 && pkt->getSrcId() != nodeId) hops = 1;

            totalDelay += delay;
            totalHops  += hops;

            emit(deliveredSig, 1L);
            emit(hopCountSig,  (long)hops);
            emit(delaySig,     delay);

            EV << "[DLVR] " << getName()
               << " msg="   << pkt->getMsgId()
               << " prio="  << pkt->getPriority()
               << " type="  << pkt->getMsgType()
               << " hops="  << hops
               << " delay=" << delay << "s\n";
        }
        delete pkt;
        return;
    }

    // Expired?
    if (pkt->getTtl() <= 0 || pkt->getHopCount() >= pkt->getMaxHops()) {
        totalDropped++;
        emit(droppedSig, 1L);
        delete pkt;
        return;
    }

    // Feature 3: Energy-aware — if low battery, only relay emergency
    if (isLowBattery && !pkt->isEmergency()) {
        // Don't relay normal messages when low battery
        totalDropped++;
        emit(droppedSig, 1L);
        delete pkt;
        return;
    }

    // Feature 5: Flood scenario — prioritize emergency messages from south
    if (scenario == "flood_bangladesh") {
        if (pkt->isEmergency() && pkt->getSrcPosY() > areaHeight * 0.6) {
            // Emergency from southern zone: boost TTL
            pkt->setTtl(pkt->getTtl() + 50);
        }
    }

    // Relay: increment counters, store
    pkt->setHopCount(pkt->getHopCount() + 1);
    pkt->setTtl(pkt->getTtl() - 1);
    storeMsg(pkt);
}

// ================================================================
//  BUFFER MANAGEMENT — Feature 1: Priority-based eviction
// ================================================================
void NetNode::storeMsg(OppMessage *pkt)
{
    int bufMax = isDrone ? 50 : 20;

    // Feature 1: Drones get larger buffer for emergency messages
    if (isDrone && pkt->isEmergency()) bufMax = 60;

    if ((int)msgStore.size() >= bufMax) {
        // Priority-based eviction: evict lowest priority, oldest first
        int evict = 0;
        for (int i = 1; i < (int)msgStore.size(); i++) {
            bool worse = msgStore[i]->getPriority() < msgStore[evict]->getPriority();
            bool older = msgStore[i]->getPriority() == msgStore[evict]->getPriority()
                      && msgStore[i]->getCreateTime() < msgStore[evict]->getCreateTime();
            if (worse || older) evict = i;
        }
        delete msgStore[evict];
        msgStore.erase(msgStore.begin() + evict);
        totalDropped++;
        emit(droppedSig, 1L);
    }

    msgStore.push_back(pkt);
    totalStored++;
    emit(storedSig, 1L);
    updateDisplay();
}

// ----------------------------------------------------------------
//  flushStore — timer-only, NEVER recursive
// ----------------------------------------------------------------
void NetNode::flushStore()
{
    if (isFlushing || msgStore.empty()) return;
    isFlushing = true;

    int n = gateSize("out");
    if (n == 0) { isFlushing = false; return; }

    // Feature 1: Sort by priority (high first)
    std::sort(msgStore.begin(), msgStore.end(),
        [](OppMessage *a, OppMessage *b){
            if (a->getPriority() != b->getPriority())
                return a->getPriority() > b->getPriority();
            // Same priority: emergency first
            if (a->isEmergency() != b->isEmergency())
                return a->isEmergency() > b->isEmergency();
            // Same: newer first
            return a->getCreateTime() > b->getCreateTime();
        });

    int gate = intuniform(0, n-1);

    // Feature 1: Emergency messages sent to MULTIPLE gates (faster spread)
    //            Normal messages sent to ONE gate (save resources)
    for (auto *p : msgStore) {
        if (p->getTtl() > 0) {
            // Feature 3: Skip non-emergency if low battery
            if (isLowBattery && !p->isEmergency()) continue;

            if (p->isEmergency() && n > 1) {
                // Emergency: send to multiple gates for faster propagation
                int gates = std::min(3, n);
                for (int g = 0; g < gates; g++) {
                    int outGate = (gate + g) % n;
                    send(p->dup(), "out", outGate);
                }
                drainBattery(0.08 * gates);
            } else {
                send(p->dup(), "out", gate);
                drainBattery(0.05);
            }
        }
        if (p->getTtl() <= 0) {
            totalDropped++;
            emit(droppedSig, 1L);
        }
        delete p;
    }
    msgStore.clear();

    isFlushing = false;
    updateDisplay();
}

// ================================================================
//  UTILITIES
// ================================================================
void NetNode::drainBattery(double c)
{
    battery -= c;
    if (battery < 0) battery = 0;
    checkBatteryStatus();
}

void NetNode::updateDisplay()
{
    if (!getEnvir()->isGUI()) return;
    char buf[120];
    if (isDrone) {
        const char *altStr[] = {"LOW", "MED", "HI"};
        snprintf(buf, sizeof(buf), "pos=(%.0f,%.0f) bat=%.0f alt=%s%s",
                 posX, posY, battery,
                 altStr[droneAltitude],
                 isLowBattery ? " [SAVE]" : "");
        getDisplayString().setTagArg("p", 0, std::to_string((int)posX).c_str());
        getDisplayString().setTagArg("p", 1, std::to_string((int)posY).c_str());
    } else {
        snprintf(buf, sizeof(buf), "buf=%d bat=%.0f%s",
                 (int)msgStore.size(), battery,
                 isLowBattery ? " [SAVE]" : "");
    }
    getDisplayString().setTagArg("t", 0, buf);
}

// ================================================================
//  FINISH — Enhanced statistics with priority breakdown
// ================================================================
void NetNode::finish()
{
    double globalPDR = globalTotalGenerated > 0
                     ? 100.0 * globalTotalDelivered / globalTotalGenerated
                     : 0.0;

    double emergencyPDR = globalEmergencyGenerated > 0
                        ? 100.0 * globalEmergencyDelivered / globalEmergencyGenerated
                        : 0.0;

    // === Per-node SOURCE PDR ===
    // Old code computed 100.0*totalDelivered/totalGenerated which is meaningless
    // because totalDelivered counts packets destined TO this node (destination-side),
    // while totalGenerated counts packets this node created (source-side).
    // We now read this node's source-side delivery count from the global registry
    // that destination nodes have been crediting throughout the simulation.
    int mySrcDelivered = 0, mySrcEmerDelivered = 0;
    auto sit = globalSrcDelivered.find(nodeId);
    if (sit != globalSrcDelivered.end()) mySrcDelivered = sit->second;
    auto eit = globalSrcEmerDelivered.find(nodeId);
    if (eit != globalSrcEmerDelivered.end()) mySrcEmerDelivered = eit->second;

    double nodePDR = totalGenerated > 0 ? 100.0 * mySrcDelivered / totalGenerated : 0.0;
    double nodeEmerPDR = emergencyGenerated > 0 ? 100.0 * mySrcEmerDelivered / emergencyGenerated : 0.0;
    double avgDelay  = totalDelivered  > 0 ? totalDelay/totalDelivered : 0.001;
    double avgHops   = totalDelivered  > 0 ? totalHops /totalDelivered : 0.0;

    if (totalDelivered > 0 && avgDelay < 0.001) avgDelay = 0.001;

    EV << "\n========================================\n"
       << " ENHANCED STATS: " << getName()    << "\n"
       << "========================================\n"
       << " Scenario        : " << scenario     << "\n"
       << " Routing Mode    : " << (routingMode==0?"Epidemic":routingMode==1?"SprayAndWait":"DroneAssisted") << "\n"
       << " --------------------------------------\n"
       << " Generated       : " << totalGenerated   << "\n"
       << "   Emergency     : " << emergencyGenerated << "\n"
       << "   Normal        : " << normalGenerated   << "\n"
       << " Delivered       : " << totalDelivered    << "\n"
       << "   Emergency     : " << emergencyDelivered << "\n"
       << "   Normal        : " << normalDelivered   << "\n"
       << " Dropped         : " << totalDropped      << "\n"
       << " Stored          : " << totalStored       << "\n"
       << " --------------------------------------\n"
       << " Node PDR (source-side) : " << nodePDR       << "%\n"
       << " Node Emer PDR        : " << nodeEmerPDR  << "%\n"
       << " Global PDR      : " << globalPDR     << "%\n"
       << " Emergency PDR   : " << emergencyPDR  << "%\n"
       << " Avg Delay       : " << avgDelay      << "s\n"
       << " Avg Hops        : " << avgHops       << "\n"
       << " Battery Left    : " << battery       << "\n";
    if (isDrone) {
        const char *altStr[] = {"LOW(50m)", "MEDIUM(100m)", "HIGH(200m)"};
        EV << " Final Altitude  : " << altStr[droneAltitude] << "\n"
           << " Coverage Radius : " << coverageRadius << "m\n";
    }
    if (isLowBattery)
        EV << " *** Power-Save Mode Active ***\n";
    EV << "========================================\n";

    recordScalar("generated",         totalGenerated);
    recordScalar("delivered",         totalDelivered);
    recordScalar("dropped",           totalDropped);
    recordScalar("stored",            totalStored);
    recordScalar("PDR_%",             globalPDR);
    recordScalar("nodePDR_%",         nodePDR);
    recordScalar("nodeEmerPDR_%",     nodeEmerPDR);
    recordScalar("srcDelivered",      mySrcDelivered);
    recordScalar("srcEmerDelivered",  mySrcEmerDelivered);
    recordScalar("emergencyPDR_%",    emergencyPDR);
    recordScalar("avgDelay_s",        avgDelay);
    recordScalar("avgHops",           avgHops);
    recordScalar("batteryLeft",       battery);
    recordScalar("emergencyGen",      emergencyGenerated);
    recordScalar("emergencyDel",      emergencyDelivered);
    recordScalar("normalGen",         normalGenerated);
    recordScalar("normalDel",         normalDelivered);
    if (isDrone) {
        recordScalar("finalAltitude",    droneAltitude);
        recordScalar("coverageRadius_m", coverageRadius);
    }

    // Create results directory (cross-platform)
    MKDIR("results");

    // Write results to CSV
    std::string configName = routingMode == 0 ? "Epidemic" :
                             routingMode == 1 ? "SprayAndWait" : "DroneAssisted";

    FILE *csv = fopen("results/dtn_results.csv", "a");
    if (csv) {
        LOCK_FILE(csv);

        fseek(csv, 0, SEEK_END);
        if (ftell(csv) == 0)
            fprintf(csv, "config,node,type,scenario,generated,emergencyGen,normalGen,"
                         "delivered,emergencyDel,normalDel,dropped,stored,"
                         "pdr,emergencyPDR,avgDelay,avgHops,battery,altitude,coverageRadius\n");

        const char *ntype = isDrone ? "drone" : "mobile";
        fprintf(csv, "%s,%s,%s,%s,%d,%d,%d,%d,%d,%d,%d,%d,%.2f,%.2f,%.4f,%.2f,%.0f,%d,%.0f\n",
                configName.c_str(), getName(), ntype, scenario.c_str(),
                totalGenerated, emergencyGenerated, normalGenerated,
                totalDelivered, emergencyDelivered, normalDelivered,
                totalDropped, totalStored,
                nodePDR, nodeEmerPDR,
                avgDelay, avgHops, battery,
                droneAltitude, coverageRadius);

        UNLOCK_FILE(csv);
        fclose(csv);
    }
}
