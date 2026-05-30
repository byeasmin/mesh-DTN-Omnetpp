packet OppMessage
{
    int    msgId        = 0;
    int    srcId        = -1;
    int    dstId        = -1;
    int    hopCount     = 0;
    int    maxHops      = 20;
    double createTime   = 0;
    bool   isEmergency  = false;
    int    priority     = 1;        // 1=LOW, 2=NORMAL, 3=EMERGENCY
    int    ttl          = 300;
    int    sprayCopies  = 6;
    int    msgType      = 0;        // 0=NORMAL, 1=SOS, 2=MEDICAL, 3=RESCUE
    double srcPosX      = 0;        // source position for geographic routing
    double srcPosY      = 0;
}
