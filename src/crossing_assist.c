#include "crossing_assist.h"

#define CA_NO_TTA 0xFFFFFFFFu

void ca_default_params(CaParams *p)
{
    p->cross_width_cm   = 600u;
    p->design_speed_cms = 100u;
    p->margin_ms        = 2000u;
    p->clear_ticks      = 5u;
    p->confirm_ticks    = 2u;
    p->hold_ms          = 500u;
    p->child_ticks      = 3u;
}

void ca_init(CaCtx *c, const CaParams *p)
{
    c->p          = *p;
    c->state      = CA_IDLE;
    c->go_ms      = 0u;
    c->threat_ms  = 0u;
    c->threat_held = 0u;
    c->child_cnt  = 0u;
    c->clear_cnt  = 0u;
    c->threat_cnt = 0u;
}

uint32_t ca_design_cross_ms(const CaParams *p)
{
    return (uint32_t)(((uint64_t)p->cross_width_cm * 1000u) / p->design_speed_cms);
}

int ca_child_update(CaCtx *c, int child_present)
{
    if (c->state != CA_IDLE) {
        return 0;
    }
    if (child_present) {
        if (c->child_cnt < 255u) c->child_cnt++;
    } else {
        c->child_cnt = 0u;
    }
    if (c->child_cnt >= c->p.child_ticks) {
        c->state = CA_WAIT;
        return 1;
    }
    return 0;
}

uint32_t ca_tta_ms(const RadarFrame *r)
{
    if (!r->valid || r->closing_cms <= 0) {
        return CA_NO_TTA;
    }
    return (uint32_t)(((uint64_t)r->range_cm * 1000u) / (uint32_t)r->closing_cms);
}

/* While waiting the whole design crossing time counts; once crossing, only
 * the part of it that is still ahead, plus the margin. */
uint32_t ca_need_ms(const CaCtx *c, uint32_t now_ms)
{
    uint32_t full = ca_design_cross_ms(&c->p);
    uint32_t left = full;

    if (c->state == CA_CROSSING) {
        uint32_t el = now_ms - c->go_ms;
        left = (el >= full) ? 0u : (full - el);
    }
    return left + c->p.margin_ms;
}

CaAction ca_step(CaCtx *c, uint32_t now_ms, const RadarFrame *r)
{
    uint32_t tta  = ca_tta_ms(r);
    int      seen = r->valid;                 /* a valid track this tick */
    int      threat = (tta != CA_NO_TTA) && (tta < ca_need_ms(c, now_ms));

    switch (c->state) {
    case CA_WAIT:
        if (threat) {
            c->clear_cnt   = 0u;              /* HOLD */
            c->threat_ms   = now_ms;
            c->threat_held = 1u;
        } else if (!seen && c->threat_held && (now_ms - c->threat_ms) < c->p.hold_ms) {
            c->clear_cnt = 0u;                /* track lost: do not trust the gap */
        } else if (c->clear_cnt < 255u) {
            c->clear_cnt++;
        }
        if (c->clear_cnt >= c->p.clear_ticks) {
            c->state      = CA_CROSSING;
            c->go_ms      = now_ms;
            c->threat_cnt = 0u;
            return CA_ACT_GO;
        }
        return CA_ACT_NONE;

    case CA_CROSSING:
        if (threat) {
            if (c->threat_cnt < 255u) c->threat_cnt++;
        } else if (seen) {
            c->threat_cnt = 0u;               /* a dropout keeps the count */
        }
        if (c->threat_cnt >= c->p.confirm_ticks) {
            c->state = CA_DONE;
            return CA_ACT_ABORT;
        }
        if ((now_ms - c->go_ms) >= ca_design_cross_ms(&c->p) + c->p.margin_ms) {
            c->state = CA_DONE;
        }
        return CA_ACT_NONE;

    default:
        return CA_ACT_NONE;
    }
}

const char *ca_state_name(CaState s)
{
    switch (s) {
    case CA_IDLE:     return "IDLE";
    case CA_WAIT:     return "WAIT";
    case CA_CROSSING: return "CROSSING";
    case CA_DONE:     return "DONE";
    default:          return "?";
    }
}
