packet BeaconMsg
{
    int    srcId       = -1;
    double srcPosX     = 0;
    double srcPosY     = 0;
    bool   srcIsDrone  = false;
    double srcBattery  = 0;
    int    srcNeighborCount = 0;
}
