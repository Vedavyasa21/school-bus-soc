#ifndef CROSSING_ASSIST_H
#define CROSSING_ASSIST_H

/* Crossing assist (extension stage).
 *
 * Runs after the Stage-1 fusion has confirmed a person waiting at the bus
 * door.  It watches a forward/rearward vehicle radar and decides:
 *   GO    - no vehicle can reach the crossing before the person is across,
 *   HOLD  - a vehicle is too close, keep waiting,
 *   ABORT - a vehicle appears while the person is crossing; an ABORT is
 *           turned into a CRITICAL alert (V2V STOP broadcast) that goes
 *           through the existing priority scheduler.
 *
 * All arithmetic is integer (cm, cm/s, ms) so that the stage can be profiled
 * on the same rv64gc/gem5 setup as the other stages.
 */

#include <stdint.h>

#define CA_TICK_MS 20u            /* radar frame period (50 Hz)            */

typedef struct {
    uint8_t  valid;               /* 1 = a vehicle track was reported      */
    uint32_t range_cm;            /* measured distance to the crossing line */
    int32_t  closing_cms;         /* measured closing speed, cm/s          */
} RadarFrame;

typedef struct {
    uint32_t cross_width_cm;      /* road width to cross (default 600)     */
    uint32_t design_speed_cms;    /* design walking speed (default 100)    */
    uint32_t margin_ms;           /* time margin (default 2000)            */
    uint8_t  clear_ticks;         /* consecutive clear ticks for GO (5)    */
    uint8_t  confirm_ticks;       /* consecutive threat ticks for ABORT (2)*/
    uint32_t hold_ms;             /* a lost threat track is kept this long (500) */
    uint8_t  child_ticks;         /* consecutive fusion hits for a child (3) */
} CaParams;

typedef enum {
    CA_IDLE = 0,                  /* no person confirmed yet               */
    CA_WAIT,                      /* person confirmed, checking the road   */
    CA_CROSSING,                  /* GO given, still monitoring            */
    CA_DONE                       /* crossing window over                  */
} CaState;

typedef enum {
    CA_ACT_NONE = 0,
    CA_ACT_GO,
    CA_ACT_ABORT
} CaAction;

typedef struct {
    CaParams p;
    CaState  state;
    uint32_t go_ms;
    uint32_t threat_ms;           /* time of the last threat tick          */
    uint8_t  threat_held;         /* a threat was seen and not yet cleared */
    uint8_t  child_cnt;
    uint8_t  clear_cnt;
    uint8_t  threat_cnt;
} CaCtx;

void     ca_default_params(CaParams *p);
void     ca_init(CaCtx *c, const CaParams *p);
/* Feed one fusion decision (child_present) while in CA_IDLE; returns 1 when
 * the person at the door is confirmed. */
int      ca_child_update(CaCtx *c, int child_present);
/* One radar tick.  Returns GO once, ABORT once, otherwise NONE. */
CaAction ca_step(CaCtx *c, uint32_t now_ms, const RadarFrame *r);
/* Time to cross the road at the design speed, in ms. */
uint32_t ca_design_cross_ms(const CaParams *p);
/* Largest time-to-arrival that still counts as a threat at 'now_ms'. */
uint32_t ca_need_ms(const CaCtx *c, uint32_t now_ms);
/* Time to arrival in ms (0xFFFFFFFF when not approaching). */
uint32_t ca_tta_ms(const RadarFrame *r);
const char *ca_state_name(CaState s);

#endif /* CROSSING_ASSIST_H */
