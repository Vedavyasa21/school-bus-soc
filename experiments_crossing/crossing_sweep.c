/* crossing_sweep.c - crossing-assist experiments (extension of the paper).
 *
 * Part 1  Controller level: 100 seeds x 24 crossing episodes, three designs
 *         (NO-ASSIST, CHECK-ONCE, FULL) and one-factor sweeps over radar
 *         range, time margin, radar dropout and vehicle response lag.  The
 *         ABORT alert is delivered after its 9 ms service only (no queue).
 * Part 2  Scheduler level: the ABORT alerts of the FULL design are injected as
 *         CRITICAL events into the N = 1,000 LONG_RAW and LONG_REFRAC25
 *         background streams (same generator, same seeds and loads as the
 *         paper) and served by six existing policies.
 *
 * sweep.c is included unchanged; only its policy simulators are used.
 * All quantities are integer ms / cm / cm/s.
 */
#include "sensor_input.h"
#define main sweep_main_unused
#include "sweep.c"
#undef main
#include "crossing_assist.h"

#define N_SEEDS   100
#define N_EP      24                 /* 1000 + 24 <= MAX_EVENTS */
#define V2V_MS    100u               /* assumed V2V link latency */
#define DECEL_CMS2 500u              /* vehicle braking, same a as Eq. (2) */
#define CHILD_TIMEOUT_MS 3000u
#define EP_LIMIT_MS 60000u
#define ABORT_SERVICE_MS 9u

typedef struct {
    uint32_t noise_seed;
    int      veh;                    /* 0 none, 1 visible approach, 2 late emergence */
    uint32_t v_cms;                  /* true vehicle speed */
    uint32_t d0_cm;                  /* true distance to the crossing line at t = 0 */
    uint32_t emerge_ms;              /* first time the vehicle is not occluded */
    uint32_t child_cms;              /* true walking speed */
    uint32_t start_frac;             /* position in the background stream, 0..999999 */
    int      confirm_ms;             /* time the person is confirmed, -1 = timeout */
} Episode;

typedef struct {
    CaParams ca;
    uint32_t range_max_cm;
    uint32_t drop_pct;
    uint32_t tau_v_ms;               /* vehicle response lag after V2V */
} Cfg;

typedef enum { D_NOASSIST = 0, D_ONCE = 1, D_FULL = 2 } Design;

typedef struct { int go_ms; int abort_ms; } EpRun;

static Episode eps[N_SEEDS][N_EP];
static int seed_base = 0;           /* 0: design seeds 1-100, 100: held-out seeds 101-200 */

/* ---- deterministic hashing so every configuration sees the same noise ---- */
static uint32_t mix32(uint32_t x)
{
    x += 0x9E3779B9u;
    x = (x ^ (x >> 16)) * 0x85EBCA6Bu;
    x = (x ^ (x >> 13)) * 0xC2B2AE35u;
    return x ^ (x >> 16);
}
static uint32_t h_u32(uint32_t seed, uint32_t k, uint32_t c)
{
    return mix32(mix32(seed ^ (k * 2654435761u)) + c * 40503u);
}
static int h_range(uint32_t seed, uint32_t k, uint32_t c, int lo, int hi)
{
    return lo + (int)(h_u32(seed, k, c) % (uint32_t)(hi - lo + 1));
}
/* triangular noise in [-amp, amp], same shape as the sensor generator */
static int h_noise(uint32_t seed, uint32_t k, uint32_t c, int amp)
{
    return (h_range(seed, k, c, 0, 2 * amp) + h_range(seed, k, c + 1u, 0, 2 * amp)) / 2 - amp;
}

/* ---- person waiting at the door: Table-4 "standing" pattern, 50-150 cm ---- */
static int confirm_time(const CaParams *p, uint32_t seed)
{
    CaCtx c;
    uint32_t t = 0, k = 0;
    int dist = h_range(seed, 0u, 901u, 50, 150);

    ca_init(&c, p);
    while (t < CHILD_TIMEOUT_MS) {
        SensorFrame f;
        FusionResult r;
        int us, prox;
        k++;
        t += (uint32_t)h_range(seed, k, 902u, 4, 9);
        us = dist + h_noise(seed, k, 903u, 6);
        if (us < 5) us = 5;
        if (us > US_MAX_RANGE_CM) us = US_MAX_RANGE_CM;
        if (h_range(seed, k, 905u, 0, 99) < 3) us = US_INVALID;
        prox = dist + h_noise(seed, k, 906u, 4);
        if (prox < 3) prox = 3;
        if (prox > PROX_MAX_RANGE_CM) prox = PROX_MAX_RANGE_CM;
        memset(&f, 0, sizeof(f));
        f.event_id = k; f.timestamp_ms = t;
        f.ultrasonic_cm = (uint16_t)us; f.proximity_cm = (uint16_t)prox;
        f.motion_level = (uint8_t)h_range(seed, k, 908u, 0, 15);
        f.door_open = 1u; f.child_truth = 1u; f.scene = SCENE_CHILD_STANDING;
        fusion_process(&f, &r);
        if (ca_child_update(&c, r.child_present)) return (int)t;
    }
    return -1;
}

static void make_episodes(const CaParams *p)
{
    int s, e;
    for (s = 0; s < N_SEEDS; s++) {
        for (e = 0; e < N_EP; e++) {
            Episode *ep = &eps[s][e];
            uint32_t sd = mix32((uint32_t)(seed_base + s + 1) * 1000u + (uint32_t)e);
            int cls = h_range(sd, 0u, 1u, 0, 99);
            uint32_t kmh = (uint32_t)h_range(sd, 0u, 2u, 20, 50);
            memset(ep, 0, sizeof(*ep));
            ep->noise_seed = mix32(sd ^ 0xA5A5A5A5u);
            ep->v_cms      = kmh * 1000u / 36u;
            ep->child_cms  = (uint32_t)h_range(sd, 0u, 3u, 60, 160);
            ep->start_frac = h_u32(sd, 0u, 4u) % 1000000u;
            if (cls < 30) {
                ep->veh = 0;
            } else if (cls < 70) {
                ep->veh   = 1;
                ep->d0_cm = (uint32_t)h_range(sd, 0u, 5u, 3000, 15000);
            } else {
                uint32_t r_e;
                ep->veh       = 2;
                ep->emerge_ms = (uint32_t)h_range(sd, 0u, 6u, 1000, 5000);
                r_e           = (uint32_t)h_range(sd, 0u, 7u, 2000, 7000);
                ep->d0_cm     = r_e + (uint32_t)(((uint64_t)ep->v_cms * ep->emerge_ms) / 1000u);
            }
            ep->confirm_ms = confirm_time(p, sd);
        }
    }
}

/* true distance (cm) of the vehicle to the line at time t, -1 once it passed */
static int64_t veh_dist(const Episode *ep, uint32_t t)
{
    int64_t d = (int64_t)ep->d0_cm - ((int64_t)ep->v_cms * (int64_t)t) / 1000;
    return d;
}
static uint32_t veh_arrival_ms(const Episode *ep)
{
    return (uint32_t)(((uint64_t)ep->d0_cm * 1000u) / ep->v_cms);
}
static uint32_t child_cross_ms(const Episode *ep, const CaParams *p)
{
    return (uint32_t)(((uint64_t)p->cross_width_cm * 1000u) / ep->child_cms);
}

static void radar(const Episode *ep, const Cfg *g, uint32_t t, uint32_t k, RadarFrame *r)
{
    int64_t d;
    memset(r, 0, sizeof(*r));
    if (!ep->veh || t < ep->emerge_ms) return;
    d = veh_dist(ep, t);
    if (d < 0 || d > (int64_t)g->range_max_cm) return;
    if (h_range(ep->noise_seed, k, 10u, 0, 99) < (int)g->drop_pct) return;
    {
        int amp = 100 + (int)(d / 50);                       /* 1 m + 2 % of range */
        int64_t m = d + h_noise(ep->noise_seed, k, 11u, amp);
        int v = (int)ep->v_cms + h_noise(ep->noise_seed, k, 13u, 42);  /* +/-1.5 km/h */
        r->valid = 1u;
        r->range_cm = (uint32_t)(m > 0 ? m : 0);
        r->closing_cms = v;
    }
}

static void run_episode(const Episode *ep, const Cfg *g, Design ds, EpRun *o)
{
    CaCtx c;
    uint32_t t, k = 0;

    o->go_ms = -1; o->abort_ms = -1;
    if (ep->confirm_ms < 0) return;
    if (ds == D_NOASSIST) { o->go_ms = ep->confirm_ms; return; }

    ca_init(&c, &g->ca);
    c.state = CA_WAIT;
    for (t = (uint32_t)ep->confirm_ms; t < EP_LIMIT_MS; t += CA_TICK_MS) {
        RadarFrame r;
        CaAction a;
        radar(ep, g, t, ++k, &r);
        a = ca_step(&c, t, &r);
        if (a == CA_ACT_GO) {
            o->go_ms = (int)t;
            if (ds == D_ONCE) return;
        } else if (a == CA_ACT_ABORT) {
            o->abort_ms = (int)t;
            return;
        }
        if (c.state == CA_DONE) return;
    }
}

/* the vehicle can stop before the line when told at time t_rx */
static int can_stop(const Episode *ep, const Cfg *g, uint32_t t_rx)
{
    int64_t need = ((int64_t)ep->v_cms * g->tau_v_ms) / 1000
                 + ((int64_t)ep->v_cms * ep->v_cms) / (2 * (int64_t)DECEL_CMS2);
    return veh_dist(ep, t_rx) >= need;
}

/* would the vehicle reach the line while the person is on the road? */
static int exposed(const Episode *ep, const Cfg *g, const EpRun *o)
{
    uint32_t arr;
    if (o->go_ms < 0 || !ep->veh) return 0;
    arr = veh_arrival_ms(ep);
    return arr >= (uint32_t)o->go_ms &&
           arr <= (uint32_t)o->go_ms + child_cross_ms(ep, &g->ca);
}

/* rx_ms < 0: alert never delivered */
static int conflict(const Episode *ep, const Cfg *g, const EpRun *o, int64_t rx_ms)
{
    if (!exposed(ep, g, o)) return 0;
    if (rx_ms < 0) return 1;
    return !can_stop(ep, g, (uint32_t)rx_ms);
}

static void default_cfg(Cfg *g)
{
    ca_default_params(&g->ca);
    g->range_max_cm = 15000u;
    g->drop_pct     = 5u;
    g->tau_v_ms     = 1000u;
}

static void ctrl_row(FILE *fp, const char *factor, long value, const Cfg *g)
{
    static const char *DN[3] = { "NO-ASSIST", "CHECK-ONCE", "FULL" };
    int d, s, e;
    for (d = 0; d < 3; d++) {
        long n = 0, conf = 0, veh = 0, go = 0, expo = 0, cft = 0;
        long ab = 0, ab_need = 0, ab_late = 0, noab = 0, held = 0;
        long long wait = 0;
        long wmax = 0;
        for (s = 0; s < N_SEEDS; s++) {
            for (e = 0; e < N_EP; e++) {
                const Episode *ep = &eps[s][e];
                EpRun o;
                int64_t rx = -1;
                n++;
                if (ep->veh) veh++;
                if (ep->confirm_ms < 0) continue;
                conf++;
                run_episode(ep, g, (Design)d, &o);
                if (o.go_ms >= 0) {
                    long w = (long)o.go_ms - ep->confirm_ms;
                    go++;
                    wait += w;
                    if (w > wmax) wmax = w;
                    if (w > 1000) held++;
                }
                if (o.abort_ms >= 0) {
                    ab++;
                    rx = (int64_t)o.abort_ms + ABORT_SERVICE_MS + V2V_MS;
                    if (!exposed(ep, g, &o)) ab_need++;
                }
                if (exposed(ep, g, &o)) {
                    expo++;
                    if (conflict(ep, g, &o, rx)) {
                        cft++;
                        if (o.abort_ms < 0) noab++; else ab_late++;
                    }
                }
            }
        }
        fprintf(fp, "%s,%ld,%s,%ld,%ld,%ld,%ld,%ld,%ld,%ld,%ld,%ld,%ld,%ld,%lld,%ld\n",
                factor, value, DN[d], n, conf, veh, go, expo, cft,
                noab, ab_late, ab, ab_need, held, wait, wmax);
    }
}

static int cmp_ev(const void *a, const void *b)
{
    const SchedEvent *x = (const SchedEvent *)a, *y = (const SchedEvent *)b;
    if (x->arrival_ms != y->arrival_ms) return x->arrival_ms < y->arrival_ms ? -1 : 1;
    return x->event_id < y->event_id ? -1 : (x->event_id > y->event_id);
}

static void sched_level(FILE *fp, const Cfg *g)
{
    static const unsigned loads[] = {
        50, 75, 100, 110, 120, 125, 130, 140, 150, 175, 200, 300, 400
    };
    static const int pols[] = { 0, 2, 5, 6, 7, 11 };
    static SchedEvent ref_ev[MAX_EVENTS], mix[MAX_EVENTS];
    static uint32_t ref_end[MAX_EVENTS], fin[MAX_EVENTS];
    static uint8_t dropped[MAX_EVENTS];
    int s, e, i, li, pi, md;

    for (s = 0; s < N_SEEDS; s++) {
        EpRun runs[N_EP];
        int n, mref;
        sensor_init((uint32_t)(seed_base + s + 1));
        n = sensor_generate_frames(frames, 1000);
        for (i = 0; i < n; i++) {
            SourceTask src;
            fusion_process(&frames[i], &fres[i]);
            danger_classify(&frames[i], &fres[i], &dres[i]);
            src = scheduler_source_from_scores(fres[i].us_score, fres[i].prox_score, fres[i].motion_score);
            scheduler_build_event(&base_ev[i], frames[i].event_id, frames[i].timestamp_ms,
                                  dres[i].zone, dres[i].risk_score, fres[i].confidence,
                                  fres[i].est_distance_cm, src);
        }
        mref = coalesce_refrac25(base_ev, n, 25u, ref_ev, ref_end, NULL);
        for (e = 0; e < N_EP; e++) run_episode(&eps[s][e], g, D_FULL, &runs[e]);

        for (md = 0; md < 2; md++) {
            const SchedEvent *src_ev = md ? ref_ev : base_ev;
            int m = md ? mref : n;
            for (li = 0; li < (int)(sizeof(loads) / sizeof(loads[0])); li++) {
                unsigned load = loads[li];
                uint32_t horizon;
                int tot = 0, crit_bg = 0;
                for (i = 0; i < m; i++) {
                    mix[tot] = src_ev[i];
                    mix[tot].arrival_ms = (uint32_t)(((uint64_t)src_ev[i].arrival_ms * 100u) / load);
                    if (mix[tot].zone == ZONE_CRITICAL) crit_bg++;
                    tot++;
                }
                horizon = mix[tot - 1].arrival_ms;
                for (e = 0; e < N_EP; e++) {
                    uint32_t at;
                    if (runs[e].abort_ms < 0) continue;
                    at = (uint32_t)(((uint64_t)eps[s][e].start_frac * horizon) / 1000000u);
                    scheduler_build_event(&mix[tot], 100000u + (uint32_t)e, at,
                                          ZONE_CRITICAL, 100u, 100u, 0u, SRC_PROXIMITY);
                    tot++;
                }
                qsort(mix, (size_t)tot, sizeof(SchedEvent), cmp_ev);
                for (pi = 0; pi < (int)(sizeof(pols) / sizeof(pols[0])); pi++) {
                    long na = 0, miss = 0, drop = 0, cft = 0, cft0 = 0, bg_miss = 0;
                    long lmax = 0;
                    long long lsum = 0;
                    memset(fin, 0, sizeof(fin));
                    fast_sim_ext(mix, tot, pols[pi], fin, dropped);
                    for (i = 0; i < tot; i++) {
                        long lat = (long)(fin[i] - mix[i].arrival_ms);
                        if (mix[i].event_id < 100000u) {
                            if (mix[i].zone == ZONE_CRITICAL &&
                                (dropped[i] || (uint32_t)lat > mix[i].deadline_ms)) bg_miss++;
                            continue;
                        }
                        e = (int)(mix[i].event_id - 100000u);
                        na++;
                        if (dropped[i]) {
                            drop++; miss++;
                        } else {
                            lsum += lat;
                            if (lat > lmax) lmax = lat;
                            if ((uint32_t)lat > mix[i].deadline_ms) miss++;
                        }
                        {
                            const Episode *ep = &eps[s][e];
                            int64_t rx0 = (int64_t)runs[e].abort_ms + ABORT_SERVICE_MS + V2V_MS;
                            int64_t rx  = dropped[i] ? -1 : (int64_t)runs[e].abort_ms + lat + V2V_MS;
                            cft0 += conflict(ep, g, &runs[e], rx0);
                            cft  += conflict(ep, g, &runs[e], rx);
                        }
                    }
                    fprintf(fp, "%s,%d,%u,%s,%ld,%ld,%ld,%lld,%ld,%ld,%ld,%d,%ld\n",
                            md ? "LONG_REFRAC25" : "LONG_RAW", seed_base + s + 1, load, POL_NAME[pols[pi]],
                            na, miss, drop, lsum, lmax, cft, cft0, crit_bg, bg_miss);
                }
            }
        }
    }
}

#ifndef CROSSING_NO_MAIN            /* crossing_demo.c reuses everything above */
int main(void)
{
    static const long r_m[] = { 40, 60, 80, 100, 120, 150, 200 };
    static const long mg[]  = { 0, 500, 1000, 1500, 2000, 3000, 4000 };
    static const long dr[]  = { 0, 5, 10, 20, 30 };
    static const long tv[]  = { 500, 1000, 1500, 2000, 2500 };
    static const long hd[]  = { 0, 250, 500, 1000 };
    int sp;
    Cfg g;
    FILE *fc, *fe, *fs;
    size_t i;
    int s, e;

    default_cfg(&g);
    fe = fopen("results/episodes.csv", "w");
    if (!fe) { perror("results/episodes.csv"); return 1; }
    fprintf(fe, "seed,ep,veh,v_cms,d0_cm,emerge_ms,child_cms,confirm_ms,arrival_ms,cross_ms,"
                "go_noassist,go_once,go_full,abort_full,exp_noassist,exp_once,exp_full,cft_full\n");
    for (sp = 0; sp < 2; sp++) {
    seed_base = sp * 100;
    make_episodes(&g.ca);
    for (s = 0; s < N_SEEDS; s++) {
        for (e = 0; e < N_EP; e++) {
            const Episode *ep = &eps[s][e];
            EpRun a, b, c;
            int64_t rx;
            run_episode(ep, &g, D_NOASSIST, &a);
            run_episode(ep, &g, D_ONCE, &b);
            run_episode(ep, &g, D_FULL, &c);
            rx = c.abort_ms < 0 ? -1 : (int64_t)c.abort_ms + ABORT_SERVICE_MS + V2V_MS;
            fprintf(fe, "%d,%d,%d,%u,%u,%u,%u,%d,%ld,%u,%d,%d,%d,%d,%d,%d,%d,%d\n",
                    seed_base + s + 1, e, ep->veh, ep->v_cms, ep->d0_cm, ep->emerge_ms, ep->child_cms,
                    ep->confirm_ms, ep->veh ? (long)veh_arrival_ms(ep) : -1L,
                    child_cross_ms(ep, &g.ca), a.go_ms, b.go_ms, c.go_ms, c.abort_ms,
                    exposed(ep, &g, &a), exposed(ep, &g, &b), exposed(ep, &g, &c),
                    conflict(ep, &g, &c, rx));
        }
    }
    }
    fclose(fe);
    seed_base = 0;
    make_episodes(&g.ca);

    fc = fopen("results/controller_sweep.csv", "w");
    if (!fc) { perror("results/controller_sweep.csv"); return 1; }
    fprintf(fc, "factor,value,design,n,confirmed,veh,go,exposed,conflict,cft_noabort,cft_late,"
                "aborts,aborts_needless,held_gt1s,wait_sum_ms,wait_max_ms\n");
    ctrl_row(fc, "default", 0, &g);
    for (i = 0; i < sizeof(r_m) / sizeof(r_m[0]); i++) {
        Cfg h = g; h.range_max_cm = (uint32_t)(r_m[i] * 100); ctrl_row(fc, "range_m", r_m[i], &h);
    }
    for (i = 0; i < sizeof(mg) / sizeof(mg[0]); i++) {
        Cfg h = g; h.ca.margin_ms = (uint32_t)mg[i]; ctrl_row(fc, "margin_ms", mg[i], &h);
    }
    for (i = 0; i < sizeof(dr) / sizeof(dr[0]); i++) {
        Cfg h = g; h.drop_pct = (uint32_t)dr[i]; ctrl_row(fc, "dropout_pct", dr[i], &h);
    }
    for (i = 0; i < sizeof(tv) / sizeof(tv[0]); i++) {
        Cfg h = g; h.tau_v_ms = (uint32_t)tv[i]; ctrl_row(fc, "tau_v_ms", tv[i], &h);
    }
    for (i = 0; i < sizeof(hd) / sizeof(hd[0]); i++) {
        Cfg h = g; h.ca.hold_ms = (uint32_t)hd[i]; h.drop_pct = 20u; ctrl_row(fc, "hold_ms_at_20pct_dropout", hd[i], &h);
    }
    seed_base = 100;
    make_episodes(&g.ca);
    ctrl_row(fc, "holdout", 0, &g);
    fclose(fc);

    fs = fopen("results/scheduler_sweep.csv", "w");
    if (!fs) { perror("results/scheduler_sweep.csv"); return 1; }
    fprintf(fs, "stream,seed,load,policy,alerts,miss,drop,lat_sum_ms,lat_max_ms,"
                "conflict,conflict_noqueue,bg_crit,bg_crit_miss\n");
    for (sp = 0; sp < 2; sp++) {
        seed_base = sp * 100;
        make_episodes(&g.ca);
        sched_level(fs, &g);
    }
    fclose(fs);
    return 0;
}
#endif
