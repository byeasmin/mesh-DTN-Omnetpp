// ================================================================
//  NetNode.h  —  Enhanced DTN Mesh Simulation
//
//  OMNeT++ 6.4.0 compatible
//
//  Unique Features:
//    1. Emergency Priority-Based Message Routing
//    2. Adaptive Drone Movement (Smart Drone Path — cluster-seeking)
//    3. Energy-Aware Routing Decision (battery threshold)
//    4. Variable Drone Altitude = Variable Coverage
//    5. Flood-Resilient Scenario (Bangladesh Context)
// ================================================================

#ifndef __NETNODE_H__
#define __NETNODE_H__

#include <omnetpp.h>
#include <vector>
#include <string>
#include <set>
#include <map>
#include <algorithm>
#include <cmath>
#include "OppMessage_m.h"
#include "BeaconMsg_m.h"
#include "DroneMove_m.h"

using namespace omnetpp;

class NetNode : public cSimpleModule
{
  private:
    // Parameters
    int         nodeId;
    std::string nodeType;
    bool        isDrone;
    double      battery;
    int         routingMode;
    double      droneSpeed;
    double      areaWidth, areaHeight;
    int         totalNodes;

    // === Feature 3: Energy-Aware ===
    double      batteryThreshold;   // % threshold for power-save mode
    bool        isLowBattery;       // true when battery < threshold

    // === Feature 4: Drone Altitude ===
    int         droneAltitude;      // 0=LOW(50m), 1=MEDIUM(100m), 2=HIGH(200m)
    double      coverageRadius;     // current coverage radius (altitude-dependent)
    double      altitudeChangeTimer; // time until next altitude change

    // === Feature 5: Flood Scenario ===
    std::string scenario;           // "generic" or "flood_bangladesh"

    // Drone position
    double posX, posY, targetX, targetY;

    // Buffer
    std::vector<OppMessage*> msgStore;

    // Tracking
    std::set<int> seenIds;
    std::set<int> deliveredIds;

    // === Feature 2: Smart Drone — neighbor tracking ===
    struct NeighborInfo {
        double posX, posY;
        double battery;
        bool   isDrone;
        int    neighborCount;
        simtime_t lastSeen;
    };
    std::map<int, NeighborInfo> neighborMap;

    bool isFlushing;

    // Per-node Statistics
    int    totalGenerated, totalDelivered, totalDropped, totalStored;
    double totalDelay, totalHops;

    // === Source-side delivery tracking (for meaningful per-node SOURCE PDR) ===
    // totalDelivered counts packets destined TO this node (destination-side).
    // For per-node PDR (of the packets I CREATED, how many reached destination?)
    // we track srcDelivered via a global map that the destination node updates
    // when a packet reaches it.
    int    srcDelivered;
    int    srcEmergencyDelivered;

    // === Feature 1: Priority-based stats ===
    int    emergencyGenerated, emergencyDelivered;
    int    normalGenerated, normalDelivered;

    // === Initial battery captured at initialize() for correct % calc ===
    double initialBattery;

    // Static (network-wide) counters
    static int globalTotalGenerated;
    static int globalTotalDelivered;
    static int globalEmergencyGenerated;
    static int globalEmergencyDelivered;

    // === Source-delivery registry: msgId -> (srcId, isEmergency) ===
    // Destination node looks up the source of a delivered packet and credits
    // that source's srcDelivered counter. This makes per-node SOURCE PDR vary
    // per node, instead of cloning the network-wide PDR.
    struct SrcRecord { int srcId; bool emergency; };
    static std::map<int, SrcRecord> globalMsgSource;

    // === Per-node source-delivery counters (indexed by nodeId) ===
    // Updated by the destination node when a packet is delivered.
    // Read by the source node's finish() to compute its own SOURCE PDR.
    static std::map<int, int> globalSrcDelivered;
    static std::map<int, int> globalSrcEmerDelivered;

    // Signals
    simsignal_t deliveredSig, droppedSig, storedSig, hopCountSig, delaySig;
    simsignal_t batterySig, altitudeSig, priorityDeliveredSig;

    // Timers
    cMessage  *genTimer, *beaconTimer, *flushTimer;
    cMessage  *altitudeTimer;   // Feature 4: altitude change timer
    DroneMove *moveTimer;

    static int globalMsgCounter;

  protected:
    virtual void initialize()               override;
    virtual void handleMessage(cMessage *m) override;
    virtual void finish()                   override;

  private:
    // Core flow
    void generateMsg();
    void sendBeacon();
    void handleOppMsg(OppMessage *pkt);
    void handleBeacon(BeaconMsg *b);

    // Forwarding
    void forwardNew(OppMessage *pkt, int n);
    void epidemicSend(OppMessage *pkt, int n);
    void sprayAndWaitSend(OppMessage *pkt, int n);
    void droneAssistedSend(OppMessage *pkt, int n);

    // Buffer (Feature 1: priority-based eviction)
    void storeMsg(OppMessage *pkt);
    void flushStore();

    // Drone mobility
    void pickNewWaypoint();
    void moveDrone();

    // === Feature 2: Smart Drone Movement ===
    void pickSmartWaypoint();
    int  findMostIsolatedCluster();

    // === Feature 3: Energy-Aware ===
    bool canForwardMessage(OppMessage *pkt);
    void checkBatteryStatus();

    // === Feature 4: Drone Altitude ===
    void changeAltitude();
    double getCoverageRadius(int alt);

    // Utilities
    void drainBattery(double cost);
    void updateDisplay();
};

#endif
