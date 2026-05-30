package meshdtn;

//
// MeshNetwork: 15 mobile nodes (m0-m14) arranged in a 5x3 grid
// plus 2 drones (drone0, drone1) that move dynamically.
//
// Connections represent opportunistic radio links (DTN).
// drone0 covers the left half of the area (m0-m2, m5-m7, m10-m11).
// drone1 covers the right half of the area (m2-m4, m7-m9, m12-m14).
// m2 and m7 are in the overlap zone, connected to both drones.
// Both drones are also connected to each other for relay.
//
network MeshNetwork
{
    parameters:
        @display("bgb=700,500;bgu=m");

    submodules:
        // ---- Mobile nodes: 5 columns x 3 rows ----
        m0:  NetNode { nodeId=0;  totalNodes=17; @display("p=80,120");  }
        m1:  NetNode { nodeId=1;  totalNodes=17; @display("p=220,40");  }
        m2:  NetNode { nodeId=2;  totalNodes=17; @display("p=360,120"); }
        m3:  NetNode { nodeId=3;  totalNodes=17; @display("p=500,40");  }
        m4:  NetNode { nodeId=4;  totalNodes=17; @display("p=620,120"); }

        m5:  NetNode { nodeId=5;  totalNodes=17; @display("p=80,240");  }
        m6:  NetNode { nodeId=6;  totalNodes=17; @display("p=220,240"); }
        m7:  NetNode { nodeId=7;  totalNodes=17; @display("p=360,240"); }
        m8:  NetNode { nodeId=8;  totalNodes=17; @display("p=500,240"); }
        m9:  NetNode { nodeId=9;  totalNodes=17; @display("p=620,240"); }

        m10: NetNode { nodeId=10; totalNodes=17; @display("p=80,380");  }
        m11: NetNode { nodeId=11; totalNodes=17; @display("p=220,380"); }
        m12: NetNode { nodeId=12; totalNodes=17; @display("p=360,380"); }
        m13: NetNode { nodeId=13; totalNodes=17; @display("p=500,380"); }
        m14: NetNode { nodeId=14; totalNodes=17; @display("p=620,380"); }

        // ---- Drones: start at centre positions, move dynamically ----
        drone0: NetNode { nodeId=15; isDrone=true; totalNodes=17; @display("p=220,200;i=misc/drone"); }
        drone1: NetNode { nodeId=16; isDrone=true; totalNodes=17; @display("p=500,200;i=misc/drone"); }

    connections allowunconnected:
        // Row 0 horizontal
        m0.out++ --> m1.in++;  m1.out++ --> m0.in++;
        m1.out++ --> m2.in++;  m2.out++ --> m1.in++;
        m2.out++ --> m3.in++;  m3.out++ --> m2.in++;
        m3.out++ --> m4.in++;  m4.out++ --> m3.in++;

        // Row 1 horizontal
        m5.out++ --> m6.in++;  m6.out++ --> m5.in++;
        m6.out++ --> m7.in++;  m7.out++ --> m6.in++;
        m7.out++ --> m8.in++;  m8.out++ --> m7.in++;
        m8.out++ --> m9.in++;  m9.out++ --> m8.in++;

        // Row 2 horizontal
        m10.out++ --> m11.in++; m11.out++ --> m10.in++;
        m11.out++ --> m12.in++; m12.out++ --> m11.in++;
        m12.out++ --> m13.in++; m13.out++ --> m12.in++;
        m13.out++ --> m14.in++; m14.out++ --> m13.in++;

        // Vertical col 0
        m0.out++ --> m5.in++;   m5.out++ --> m0.in++;
        m5.out++ --> m10.in++;  m10.out++ --> m5.in++;

        // Vertical col 1
        m1.out++ --> m6.in++;   m6.out++ --> m1.in++;
        m6.out++ --> m11.in++;  m11.out++ --> m6.in++;

        // Vertical col 2
        m2.out++ --> m7.in++;   m7.out++ --> m2.in++;
        m7.out++ --> m12.in++;  m12.out++ --> m7.in++;

        // Vertical col 3
        m3.out++ --> m8.in++;   m8.out++ --> m3.in++;
        m8.out++ --> m13.in++;  m13.out++ --> m8.in++;

        // Vertical col 4
        m4.out++ --> m9.in++;   m9.out++ --> m4.in++;
        m9.out++ --> m14.in++;  m14.out++ --> m9.in++;

        // Diagonal shortcuts (cross-links)
        m0.out++ --> m6.in++;   m6.out++ --> m0.in++;
        m1.out++ --> m7.in++;   m7.out++ --> m1.in++;
        m2.out++ --> m8.in++;   m8.out++ --> m2.in++;
        m3.out++ --> m9.in++;   m9.out++ --> m3.in++;
        m6.out++ --> m12.in++;  m12.out++ --> m6.in++;
        m7.out++ --> m13.in++;  m13.out++ --> m7.in++;
        m8.out++ --> m14.in++;  m14.out++ --> m8.in++;

        // drone0 covers left half: m0-m2, m5-m7, m10-m11 + drone1
        drone0.out++ --> m0.in++;  m0.out++ --> drone0.in++;
        drone0.out++ --> m1.in++;  m1.out++ --> drone0.in++;
        drone0.out++ --> m2.in++;  m2.out++ --> drone0.in++;
        drone0.out++ --> m5.in++;  m5.out++ --> drone0.in++;
        drone0.out++ --> m6.in++;  m6.out++ --> drone0.in++;
        drone0.out++ --> m7.in++;  m7.out++ --> drone0.in++;
        drone0.out++ --> m10.in++; m10.out++ --> drone0.in++;
        drone0.out++ --> m11.in++; m11.out++ --> drone0.in++;
        drone0.out++ --> drone1.in++; drone1.out++ --> drone0.in++;

        // drone1 covers right half: m2-m4, m7-m9, m12-m14
        drone1.out++ --> m2.in++;  m2.out++ --> drone1.in++;
        drone1.out++ --> m3.in++;  m3.out++ --> drone1.in++;
        drone1.out++ --> m4.in++;  m4.out++ --> drone1.in++;
        drone1.out++ --> m7.in++;  m7.out++ --> drone1.in++;
        drone1.out++ --> m8.in++;  m8.out++ --> drone1.in++;
        drone1.out++ --> m9.in++;  m9.out++ --> drone1.in++;
        drone1.out++ --> m12.in++; m12.out++ --> drone1.in++;
        drone1.out++ --> m13.in++; m13.out++ --> drone1.in++;
        drone1.out++ --> m14.in++; m14.out++ --> drone1.in++;
}
