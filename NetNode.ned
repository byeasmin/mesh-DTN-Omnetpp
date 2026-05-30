package meshdtn;

//
// NetNode: represents a mobile node OR a drone in the DTN mesh.
// routingMode: 0=Epidemic  1=SprayAndWait  2=DroneAssisted
//
simple NetNode
{
    parameters:
        int    nodeId                 = default(0);
        string nodeType               = default("mobile");
        bool   isDrone                = default(false);
        double battery                = default(3000);
        double sendInterval @unit(s)  = default(8s);
        int    routingMode            = default(0);
        int    totalNodes             = default(17);

        // Drone mobility parameters
        double areaWidth              = default(600);
        double areaHeight             = default(400);
        double droneSpeed @unit(mps)  = default(0mps);

        // === NEW: Feature 3 — Energy-Aware Routing ===
        double batteryThreshold       = default(30);  // % battery below which node enters power-save

        // === NEW: Feature 4 — Drone Altitude ===
        int    droneAltitude          = default(1);   // 0=LOW(50m), 1=MEDIUM(100m), 2=HIGH(200m)
        double coverageRadius         = default(150); // changes with altitude

        // === NEW: Feature 5 — Flood Scenario ===
        string scenario               = default("generic");  // "generic" or "flood_bangladesh"

        @signal[delivered](type=long);
        @signal[dropped](type=long);
        @signal[stored](type=long);
        @signal[hopCount](type=long);
        @signal[delay](type=double);
        @signal[batterySig](type=double);
        @signal[altitudeSig](type=long);
        @signal[priorityDelivered](type=long);

        @statistic[delivered](title="Packets Delivered";
            source=delivered; record=count,sum; interpolationmode=none);
        @statistic[dropped](title="Packets Dropped";
            source=dropped; record=count,sum; interpolationmode=none);
        @statistic[stored](title="Packets Stored";
            source=stored; record=count,sum; interpolationmode=none);
        @statistic[hopCount](title="Hop Count";
            source=hopCount; record=mean,max,vector; interpolationmode=none);
        @statistic[delay](title="End-to-End Delay";
            source=delay; record=mean,max,vector; interpolationmode=none);
        @statistic[batteryStat](title="Battery Level";
            source=batterySig; record=last,vector; interpolationmode=none);
        @statistic[altitudeStat](title="Drone Altitude";
            source=altitudeSig; record=last,vector; interpolationmode=none);
        @statistic[priorityDeliveredStat](title="Emergency Packets Delivered";
            source=priorityDelivered; record=count,sum; interpolationmode=none);

        @display("i=device/cellphone;bgb=600,400");

    gates:
        input  in[];
        output out[];
}
