// ================================================================
//  NetNode.cc  —  DTN Mesh Simulation
//
//  OMNeT++ 6.4.0 compatible  |  Windows + Linux + macOS
//
//  Fixes applied:
//    1. DroneMove message type used for drone timer (not plain cMessage)
//    2. totalNodes parameter replaces hardcoded intuniform(0,16)
//    3. CSV: cross-platform mkdir, file locking not needed (single-process)
//    4. Global PDR via static counters (correct network-wide metric)
//    5. DroneMove properly included and handled
//    6. Windows-compatible: _mkdir, no platform-specific file locking
//
//  Design rules (strictly followed):
//    1. seenIds   — never cleared. Prevents ANY duplicate processing.
//    2. PDR       — global: globalTotalDelivered / globalTotalGenerated.
//    3. Delay     — recorded once at first delivery, never again.
//    4. flushStore— sends dup() to ONE neighbour, then deletes store.
//                   Called only by timer (isFlushing guard).
//    5. No recursive calls: handleOppMsg -> storeMsg only (no forward).
//       Forward happens in: generateMsg() and flushStore() only.
//    6. moveTimer — DroneMove message; isScheduled() guard prevents
//                   double-scheduling.
// ================================================================

#include "NetNode.h"
#include <algorithm>
#include <cmath>
#include <cstdio>

// ================================================================
//  CROSS-PLATFORM: Directory creation
//    Windows: _mkdir(path)         from <direct.h>
//    Linux/macOS: mkdir(path,mode) from <sys/stat.h>
// ================================================================
#ifdef _WIN32
    #include <direct.h>
    #define MKDIR(path) _mkdir(path)
#else
    #include <sys/stat.h>
    #define MKDIR(path) mkdir(path, 0777)
#endif

// ================================================================
//  FILE LOCKING  —  Not needed in OMNeT++
//
//  OMNeT++ simulations are single-process; each node's finish()
//  runs sequentially, so there is no concurrent file access.
//  File locking macros are no-ops on all platforms.
// ================================================================
#define LOCK_FILE(csv)   ((void)0)
#define UNLOCK_FILE(csv) ((void)0)

Define_Module(NetNode);

int NetNode::globalMsgCounter       = 0;
int NetNode::globalTotalGenerated   = 0;
int NetNode::globalTotalDelivered   = 0;

// ================================================================
//  INITIALIZE
// ================================================================
void NetNode::initialize()
{
    nodeId      = par("nodeId").intValue();
    nodeType    = par("nodeType").stdstringValue();
    isDrone     = par("isDrone").boolValue();
    battery     = par("battery").doubleValue();
    routingMode = par("routingMode").intValue();
    droneSpeed  = par("droneSpeed").doubleValue();
    areaWidth   = par("areaWidth").doubleValue();
    areaHeight  = par("areaHeight").doubleValue();
    totalNodes  = par("totalNodes").intValue();
    isFlushing  = false;

    totalGenerated = totalDelivered = totalDropped = totalStored = 0;
    totalDelay = totalHops = 0.0;

    deliveredSig = registerSignal("delivered");
    droppedSig   = registerSignal("dropped");
    storedSig    = registerSignal("stored");
    hopCountSig  = registerSignal("hopCount");
    delaySig     = registerSignal("delay");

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

    genTimer    = new cMessage("gen");
    beaconTimer = new cMessage("beacon");
    flushTimer  = new cMessage("flush");
    moveTimer   = new DroneMove("move");
    moveTimer->setDroneId(nodeId);

    scheduleAt(simTime() + uniform(2.0, 8.0),   genTimer);
    scheduleAt(simTime() + uniform(1.0, 3.0),   beaconTimer);
    scheduleAt(simTime() + uniform(15.0, 25.0), flushTimer);
    if (isDrone)
        scheduleAt(simTime() + 0.5, moveTimer);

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

    // Handle external DroneMove messages (shouldn't happen, but safe)
    if (dynamic_cast<DroneMove*>(msg)) {
        EV << "[WARN] External DroneMove received at " << getName()
           << " — ignoring (self-message only).\n";
        delete msg;
        return;
    }
    if (auto *b = dynamic_cast<BeaconMsg*>(msg)) {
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
//  DRONE MOBILITY  —  Random Waypoint Model
// ================================================================
void NetNode::pickNewWaypoint()
{
    targetX = uniform(30, areaWidth  - 30);
    targetY = uniform(30, areaHeight - 30);
}

void NetNode::moveDrone()
{
    double dx   = targetX - posX;
    double dy   = targetY - posY;
    double dist = sqrt(dx*dx + dy*dy);
    double step = droneSpeed * 0.5;

    if (dist <= step) {
        posX = targetX; posY = targetY;
        pickNewWaypoint();
    } else {
        posX += (dx/dist)*step;
        posY += (dy/dist)*step;
    }
    updateDisplay();
}

// ================================================================
//  GENERATE  —  create and immediately forward a new message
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

    if (uniform(0,1) < 0.20) {
        pkt->setIsEmergency(true);  pkt->setPriority(3);
    } else {
        pkt->setIsEmergency(false); pkt->setPriority(intuniform(1,2));
    }

    totalGenerated++;
    globalTotalGenerated++;
    seenIds.insert(uid);
    drainBattery(1.0);

    forwardNew(pkt, n);
}

// ================================================================
//  FORWARD  —  called ONLY from generateMsg() and flushStore()
// ================================================================
void NetNode::forwardNew(OppMessage *pkt, int n)
{
    switch (routingMode) {
        case 0: epidemicSend(pkt, n);       break;
        case 1: sprayAndWaitSend(pkt, n);   break;
        case 2: droneAssistedSend(pkt, n);  break;
        default: epidemicSend(pkt, n);
    }
}

// ---- Epidemic: flood to ALL neighbours, store one copy ----
void NetNode::epidemicSend(OppMessage *pkt, int n)
{
    for (int i = 0; i < n; i++)
        send(pkt->dup(), "out", i);
    drainBattery(0.15 * n);
    storeMsg(pkt);
}

// ---- Spray-and-Wait: give half copies to one neighbour ----
void NetNode::sprayAndWaitSend(OppMessage *pkt, int n)
{
    int copies = pkt->getSprayCopies();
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

// ---- Drone-Assisted: drones flood; mobiles spray half; emergency floods ----
void NetNode::droneAssistedSend(OppMessage *pkt, int n)
{
    if (isDrone || pkt->isEmergency()) {
        for (int i = 0; i < n; i++)
            send(pkt->dup(), "out", i);
        drainBattery(0.2 * n);
    } else {
        int sprays = std::max(1, n/2);
        for (int i = 0; i < sprays; i++)
            send(pkt->dup(), "out", i);
        drainBattery(0.15 * sprays);
    }
    storeMsg(pkt);
}

// ================================================================
//  BEACON  —  discovery broadcast only, no data forwarding
// ================================================================
void NetNode::sendBeacon()
{
    int n = gateSize("out");
    for (int i = 0; i < n; i++) {
        BeaconMsg *b = new BeaconMsg("BeaconMsg");
        b->setSrcId(nodeId);
        send(b, "out", i);
    }
}

// ================================================================
//  RECEIVE  —  store only, NO forwarding
//  (forwarding happens later in flushStore)
// ================================================================
void NetNode::handleOppMsg(OppMessage *pkt)
{
    // Duplicate check (seenIds never cleared)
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

            double now   = SIMTIME_DBL(simTime());
            double created = pkt->getCreateTime();
            double delay = (now > created) ? (now - created) : 0.001;

            int hops = pkt->getHopCount();
            if (hops == 0 && pkt->getSrcId() != nodeId)
                hops = 1;

            totalDelay += delay;
            totalHops  += hops;

            emit(deliveredSig, 1L);
            emit(hopCountSig,  (long)hops);
            emit(delaySig,     delay);

            EV << "[DLVR] " << getName()
               << " msg="   << pkt->getMsgId()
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

    // Relay: increment counters, store, wait for flush
    pkt->setHopCount(pkt->getHopCount() + 1);
    pkt->setTtl(pkt->getTtl() - 1);
    storeMsg(pkt);
}

// ================================================================
//  BUFFER MANAGEMENT
// ================================================================
void NetNode::storeMsg(OppMessage *pkt)
{
    int bufMax = isDrone ? 50 : 20;

    if ((int)msgStore.size() >= bufMax) {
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
//  Sends one dup of each buffered msg to ONE random neighbour.
//  Then clears the store (prevents re-sending same msgs forever).
// ----------------------------------------------------------------
void NetNode::flushStore()
{
    if (isFlushing || msgStore.empty()) return;
    isFlushing = true;

    int n = gateSize("out");
    if (n == 0) { isFlushing = false; return; }

    // Sort: high priority first
    std::sort(msgStore.begin(), msgStore.end(),
        [](OppMessage *a, OppMessage *b){
            return a->getPriority() > b->getPriority();
        });

    int gate = intuniform(0, n-1);

    for (auto *p : msgStore) {
        if (p->getTtl() > 0) {
            send(p->dup(), "out", gate);
            drainBattery(0.05);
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
}

void NetNode::updateDisplay()
{
    if (!getEnvir()->isGUI()) return;
    char buf[80];
    if (isDrone) {
        snprintf(buf, sizeof(buf), "pos=(%.0f,%.0f) bat=%.0f", posX, posY, battery);
        getDisplayString().setTagArg("p", 0, std::to_string((int)posX).c_str());
        getDisplayString().setTagArg("p", 1, std::to_string((int)posY).c_str());
    } else {
        snprintf(buf, sizeof(buf), "buf=%d bat=%.0f", (int)msgStore.size(), battery);
    }
    getDisplayString().setTagArg("t", 0, buf);
}

// ================================================================
//  FINISH  —  print and record final statistics
// ================================================================
void NetNode::finish()
{
    double globalPDR = globalTotalGenerated > 0
                     ? 100.0 * globalTotalDelivered / globalTotalGenerated
                     : 0.0;

    double nodePDR   = totalGenerated > 0 ? 100.0*totalDelivered/totalGenerated : 0.0;
    double avgDelay  = totalDelivered  > 0 ? totalDelay/totalDelivered : 0.001;
    double avgHops   = totalDelivered  > 0 ? totalHops /totalDelivered : 0.0;

    if (totalDelivered > 0 && avgDelay < 0.001) avgDelay = 0.001;

    EV << "\n============================\n"
       << " STATS: " << getName()       << "\n"
       << "============================\n"
       << " Generated : " << totalGenerated << "\n"
       << " Delivered : " << totalDelivered  << "\n"
       << " Dropped   : " << totalDropped    << "\n"
       << " Stored    : " << totalStored     << "\n"
       << " Node PDR  : " << nodePDR   << "%\n"
       << " Global PDR: " << globalPDR << "%\n"
       << " Avg Delay : " << avgDelay  << "s\n"
       << " Avg Hops  : " << avgHops   << "\n"
       << " Battery   : " << battery   << "\n"
       << "============================\n";

    recordScalar("generated",    totalGenerated);
    recordScalar("delivered",    totalDelivered);
    recordScalar("dropped",      totalDropped);
    recordScalar("stored",       totalStored);
    recordScalar("PDR_%",        globalPDR);
    recordScalar("nodePDR_%",    nodePDR);
    recordScalar("avgDelay_s",   avgDelay);
    recordScalar("avgHops",      avgHops);
    recordScalar("batteryLeft",  battery);

    // Create results directory (cross-platform)
    MKDIR("results");

    // Write results to CSV with file locking (cross-platform)
    std::string configName = par("routingMode").intValue() == 0 ? "Epidemic" :
                             par("routingMode").intValue() == 1 ? "SprayAndWait" : "DroneAssisted";

    FILE *csv = fopen("results/dtn_results.csv", "a");
    if (csv) {
        LOCK_FILE(csv);

        fseek(csv, 0, SEEK_END);
        if (ftell(csv) == 0)
            fprintf(csv, "config,node,type,generated,delivered,dropped,stored,pdr,avgDelay,avgHops,battery\n");
        const char *ntype = isDrone ? "drone" : "mobile";
        fprintf(csv, "%s,%s,%s,%d,%d,%d,%d,%.2f,%.4f,%.2f,%.0f\n",
                configName.c_str(), getName(), ntype,
                totalGenerated, totalDelivered, totalDropped,
                totalStored, globalPDR, avgDelay, avgHops, battery);

        UNLOCK_FILE(csv);
        fclose(csv);
    }
}
