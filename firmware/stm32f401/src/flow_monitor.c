/*
 * Surveillance du deroulement de la boucle principale (`flow_monitor.h`).
 */

#include "flow_monitor.h"

/* ============================================================================
 * 1. Interface publique
 * ============================================================================ */

void flow_init(flow_monitor *flow, uint32_t required_mask)
{
    flow->required = required_mask;
    flow->seen     = 0u;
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
    const bool complete = (flow_missing(flow) == 0u);

    /* Nouvelle periode : chaque etape obligatoire doit se representer. */
    flow->seen = 0u;
    return complete;
}
