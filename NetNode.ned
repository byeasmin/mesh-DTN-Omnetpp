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
        int    totalNodes             = default(17);   // total nodes in network (15 mobile + 2 drones)

        // Drone mobility parameters
        double areaWidth              = default(600);
        double areaHeight             = default(400);
        double droneSpeed @unit(mps)  = default(0mps);

        @signal[delivered](type=long);
        @signal[dropped](type=long);
        @signal[stored](type=long);
        @signal[hopCount](type=long);
        @signal[delay](type=double);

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

        @display("i=device/cellphone;bgb=600,400");

    gates:
        input  in[];
        output out[];
}
