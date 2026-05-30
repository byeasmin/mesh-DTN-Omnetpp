// ================================================================
//  NetNode.h  —  DTN Mesh Simulation
//
//  OMNeT++ 6.4.0 compatible
//  Fixes applied:
//    - DroneMove_m.h included (DroneMove.msg now properly used)
//    - totalNodes parameter replaces magic number
//    - Static global counters for correct network-wide PDR
// ================================================================

#ifndef __NETNODE_H__
#define __NETNODE_H__

#include <omnetpp.h>
#include <vector>
#include <string>
#include <set>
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
    int         totalNodes;       // replaces hardcoded intuniform(0,16)

    // Drone position
    double posX, posY, targetX, targetY;

    // Buffer
    std::vector<OppMessage*> msgStore;

    // seenIds    : never cleared — prevents ANY duplicate processing
    // deliveredIds: tracks which msgIds were already counted as delivered
    std::set<int> seenIds;
    std::set<int> deliveredIds;

    bool isFlushing;

    // Per-node Statistics
    int    totalGenerated, totalDelivered, totalDropped, totalStored;
    double totalDelay, totalHops;

    // Static (network-wide) counters for correct global PDR
    static int globalTotalGenerated;
    static int globalTotalDelivered;

    // Signals
    simsignal_t deliveredSig, droppedSig, storedSig, hopCountSig, delaySig;

    // Timers — moveTimer uses DroneMove message type
    cMessage  *genTimer, *beaconTimer, *flushTimer;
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

    // Forwarding (called only from generateMsg and flushStore)
    void forwardNew(OppMessage *pkt, int n);
    void epidemicSend(OppMessage *pkt, int n);
    void sprayAndWaitSend(OppMessage *pkt, int n);
    void droneAssistedSend(OppMessage *pkt, int n);

    // Buffer
    void storeMsg(OppMessage *pkt);
    void flushStore();

    // Drone mobility
    void pickNewWaypoint();
    void moveDrone();

    // Utilities
    void drainBattery(double cost);
    void updateDisplay();
};

#endif
