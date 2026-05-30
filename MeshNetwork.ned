package meshdtn;

//
// MeshNetwork: 15 mobile nodes arranged in a 5x3 grid
// plus 2 drones that move dynamically.
//
// === NEW: Flood-Resilient Bangladesh Scenario ===
// In "flood_bangladesh" mode, nodes represent:
//   - Row 0: Northern villages (higher ground, more connected)
//   - Row 1: Central flood zone (partially disconnected)
//   - Row 2: Southern relief camps (isolated, drone-dependent)
//
// Connections represent opportunistic radio links (DTN).
// drone0 covers the left half; drone1 covers the right half.
// Both drones connected to each other for inter-cluster relay.
//
network MeshNetwork
{
    parameters:
        @display("bgb=700,500;bgu=m");

    submodules:
        // ---- Mobile nodes: 5 columns x 3 rows ----
        // Row 0: Northern villages (stable connectivity)
        m0:  NetNode { nodeId=0;  totalNodes=17; @display("p=80,80");  }
        m1:  NetNode { nodeId=1;  totalNodes=17; @display("p=220,60"); }
        m2:  NetNode { nodeId=2;  totalNodes=17; @display("p=360,80"); }
        m3:  NetNode { nodeId=3;  totalNodes=17; @display("p=500,60"); }
        m4:  NetNode { nodeId=4;  totalNodes=17; @display("p=620,80"); }

        // Row 1: Central flood zone (disrupted)
        m5:  NetNode { nodeId=5;  totalNodes=17; @display("p=80,220");  }
        m6:  NetNode { nodeId=6;  totalNodes=17; @display("p=220,220"); }
        m7:  NetNode { nodeId=7;  totalNodes=17; @display("p=360,220"); }
        m8:  NetNode { nodeId=8;  totalNodes=17; @display("p=500,220"); }
        m9:  NetNode { nodeId=9;  totalNodes=17; @display("p=620,220"); }

        // Row 2: Southern relief camps (isolated, drone-dependent)
        m10: NetNode { nodeId=10; totalNodes=17; @display("p=80,380");  }
        m11: NetNode { nodeId=11; totalNodes=17; @display("p=220,380"); }
        m12: NetNode { nodeId=12; totalNodes=17; @display("p=360,380"); }
        m13: NetNode { nodeId=13; totalNodes=17; @display("p=500,380"); }
        m14: NetNode { nodeId=14; totalNodes=17; @display("p=620,380"); }

        // ---- Drones: start at centre, move dynamically ----
        drone0: NetNode { nodeId=15; isDrone=true; totalNodes=17; @display("p=220,180;i=misc/drone"); }
        drone1: NetNode { nodeId=16; isDrone=true; totalNodes=17; @display("p=500,180;i=misc/drone"); }

    connections allowunconnected:
        // Row 0 horizontal (Northern: strong links)
        m0.out++ --> m1.in++;  m1.out++ --> m0.in++;
        m1.out++ --> m2.in++;  m2.out++ --> m1.in++;
        m2.out++ --> m3.in++;  m3.out++ --> m2.in++;
        m3.out++ --> m4.in++;  m4.out++ --> m3.in++;

        // Row 1 horizontal (Central: intermittent links)
        m5.out++ --> m6.in++;  m6.out++ --> m5.in++;
        m6.out++ --> m7.in++;  m7.out++ --> m6.in++;
        m7.out++ --> m8.in++;  m8.out++ --> m7.in++;
        m8.out++ --> m9.in++;  m9.out++ --> m8.in++;

        // Row 2 horizontal (Southern: weak links, mostly isolated)
        m10.out++ --> m11.in++; m11.out++ --> m10.in++;
        m11.out++ --> m12.in++; m12.out++ --> m11.in++;
        m12.out++ --> m13.in++; m13.out++ --> m12.in++;
        m13.out++ --> m14.in++; m14.out++ --> m13.in++;

        // Vertical col 0 (North-Central only, flood zone breaks South)
        m0.out++ --> m5.in++;   m5.out++ --> m0.in++;

        // Vertical col 1
        m1.out++ --> m6.in++;   m6.out++ --> m1.in++;

        // Vertical col 2
        m2.out++ --> m7.in++;   m7.out++ --> m2.in++;

        // Vertical col 3
        m3.out++ --> m8.in++;   m8.out++ --> m3.in++;

        // Vertical col 4
        m4.out++ --> m9.in++;   m9.out++ --> m4.in++;

        // Diagonal shortcuts (Northern-Central only)
        m0.out++ --> m6.in++;   m6.out++ --> m0.in++;
        m1.out++ --> m7.in++;   m7.out++ --> m1.in++;
        m2.out++ --> m8.in++;   m8.out++ --> m2.in++;
        m3.out++ --> m9.in++;   m9.out++ --> m3.in++;

        // === drone0 covers left half + connects to isolated South ===
        drone0.out++ --> m0.in++;  m0.out++ --> drone0.in++;
        drone0.out++ --> m1.in++;  m1.out++ --> drone0.in++;
        drone0.out++ --> m2.in++;  m2.out++ --> drone0.in++;
        drone0.out++ --> m5.in++;  m5.out++ --> drone0.in++;
        drone0.out++ --> m6.in++;  m6.out++ --> drone0.in++;
        drone0.out++ --> m7.in++;  m7.out++ --> drone0.in++;
        drone0.out++ --> m10.in++; m10.out++ --> drone0.in++;
        drone0.out++ --> m11.in++; m11.out++ --> drone0.in++;
        drone0.out++ --> m12.in++; m12.out++ --> drone0.in++;

        // === drone1 covers right half + connects to isolated South ===
        drone1.out++ --> m2.in++;  m2.out++ --> drone1.in++;
        drone1.out++ --> m3.in++;  m3.out++ --> drone1.in++;
        drone1.out++ --> m4.in++;  m4.out++ --> drone1.in++;
        drone1.out++ --> m7.in++;  m7.out++ --> drone1.in++;
        drone1.out++ --> m8.in++;  m8.out++ --> drone1.in++;
        drone1.out++ --> m9.in++;  m9.out++ --> drone1.in++;
        drone1.out++ --> m12.in++; m12.out++ --> drone1.in++;
        drone1.out++ --> m13.in++; m13.out++ --> drone1.in++;
        drone1.out++ --> m14.in++; m14.out++ --> drone1.in++;

        // Drones relay to each other
        drone0.out++ --> drone1.in++; drone1.out++ --> drone0.in++;
}
