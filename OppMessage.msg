packet OppMessage
{
    int    msgId        = 0;
    int    srcId        = -1;
    int    dstId        = -1;
    int    hopCount     = 0;
    int    maxHops      = 20;
    double createTime   = 0;
    bool   isEmergency  = false;
    int    priority     = 1;
    int    ttl          = 300;
    int    sprayCopies  = 6;
}
