#include "flow_monitor.h"

void flow_init(flow_monitor *flow, uint32_t required_mask)
{
    flow->required = required_mask;
    flow->seen     = 0;
}

void flow_checkpoint(flow_monitor *flow, uint32_t stage_bit)
{
    flow->seen |= stage_bit;
}

uint32_t flow_missing(const flow_monitor *flow)
{
    return flow->required & ~flow->seen;
}

bool flow_period_complete(flow_monitor *flow)
{
    bool complete = (flow_missing(flow) == 0);

    /* Nouvelle periode : chaque etape doit se representer. */
    flow->seen = 0;
    return complete;
}
