/* sweep.c - Multi-seed, multi-load scheduler experiment driver covering:
 *   - 9 policies (including 2x2 factorial ablation: risk-only & aging-only)
 *   - RAW_40, COAL_40 (25 ms track coalescing), LONG_RAW (N=1000), LONG_COAL (N=1000)
 *   - CPU50_1000 (50 MHz MinorCPU + 1.5x RTOS overhead = 109 us/event pure-CPU model)
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "sensor_input.h"
#include "sensor_fusion.h"
#include "danger_detection.h"
#include "priority_scheduler.h"

#define NPOL 9
#define NPOL_EXT 14
static const char *POL_NAME[NPOL_EXT] = {
    "FIFO", "FIXED-SENSOR", "SAFETY-AWARE", "SA-RISK-ONLY", "SA-AGING-ONLY",
    "ZONE-FIFO", "EDF", "P-ZONE-FIFO", "P-EDF",
    "ZONE-LIFO", "GLOBAL-LIFO", "DROP-EXPIRED", "BOUNDED-Q4", "LATEST-SLOT"
};

static SensorFrame  frames[MAX_EVENTS];
static FusionResult fres[MAX_EVENTS];
static DangerResult dres[MAX_EVENTS];
static SchedEvent   base_ev[MAX_EVENTS], coal_ev[MAX_EVENTS], events[MAX_EVENTS];
static uint32_t     coal_end_base[MAX_EVENTS], raw_end_base[MAX_EVENTS];

static int is_preempt(int pol) { return (pol == 7 || pol == 8); }

static int pick_compare(const SchedEvent *e, int i, int j, int pol, uint32_t now)
{
    long ki, kj;
    if (j < 0) return 1;
    if (pol == 0) {
        ki = (long)e[i].arrival_ms;
        kj = (long)e[j].arrival_ms;
    } else if (pol == 1) {
        int pi = 10 - (int)e[i].fixed_priority;
        int pj = 10 - (int)e[j].fixed_priority;
        if (pi != pj) return pi > pj;
        ki = (long)e[i].arrival_ms;
        kj = (long)e[j].arrival_ms;
    } else if (pol == 2 || pol == 3 || pol == 4 || pol == 5 || pol == 7) {
        int zi = (int)e[i].zone;
        int zj = (int)e[j].zone;
        if (pol == 2 || pol == 4) {
            uint32_t wi = (now > e[i].arrival_ms) ? (now - e[i].arrival_ms) : 0u;
            uint32_t wj = (now > e[j].arrival_ms) ? (now - e[j].arrival_ms) : 0u;
            if (zi == (int)ZONE_SAFE && wi >= STARVATION_LIMIT_MS) zi = (int)ZONE_WARNING;
            if (zj == (int)ZONE_SAFE && wj >= STARVATION_LIMIT_MS) zj = (int)ZONE_WARNING;
        }
        if (zi != zj) return zi > zj;
        if (pol == 2 || pol == 3) {
            if (e[i].risk != e[j].risk) return e[i].risk > e[j].risk;
        }
        ki = (long)e[i].arrival_ms;
        kj = (long)e[j].arrival_ms;
    } else {
        /* EDF / P-EDF */
        ki = (long)e[i].arrival_ms + (long)e[i].deadline_ms;
        kj = (long)e[j].arrival_ms + (long)e[j].deadline_ms;
    }
    if (ki != kj) return ki < kj;
    return e[i].event_id < e[j].event_id;
}

static void fast_sim(const SchedEvent *e, int n, int pol, uint32_t *fin)
{
    static uint32_t rem[MAX_EVENTS];
    int done = 0, cur = -1, i;
    int next_unarrived = 0;
    uint32_t t = 0;
    int preempt = is_preempt(pol);

    for (i = 0; i < n; i++) rem[i] = e[i].service_ms;

    while (done < n) {
        while (next_unarrived < n && e[next_unarrived].arrival_ms <= t) {
            next_unarrived++;
        }
        if (preempt || cur < 0) {
            int best = -1;
            for (i = 0; i < next_unarrived; i++) {
                if (rem[i] > 0 && pick_compare(e, i, best, pol, t)) {
                    best = i;
                }
            }
            cur = best;
        }
        if (cur < 0) {
            if (next_unarrived < n) {
                t = e[next_unarrived].arrival_ms;
                continue;
            }
            break;
        }
        {
            uint32_t step = rem[cur];
            if (preempt && next_unarrived < n) {
                uint32_t dt_arr = e[next_unarrived].arrival_ms - t;
                if (dt_arr < step) step = dt_arr;
            }
            t += step;
            rem[cur] -= step;
            if (rem[cur] == 0) {
                fin[cur] = t;
                done++;
                cur = -1;
            }
        }
    }
}

/* Coalesce consecutive WARNING/CRITICAL frames separated by <= win_ms nominal */
static int coalesce_stream(const SchedEvent *in, int n, uint32_t win_ms,
                           SchedEvent *out, uint32_t *out_end_t)
{
    int m = 0, i;
    int open_idx[3] = { -1, -1, -1 };
    uint32_t last_t[3] = { 0, 0, 0 };

    for (i = 0; i < n; i++) {
        int z = (int)in[i].zone;
        if (z > (int)ZONE_SAFE && open_idx[z] >= 0 &&
            (in[i].arrival_ms - last_t[z]) <= win_ms) {
            int oi = open_idx[z];
            if (in[i].risk > out[oi].risk) out[oi].risk = in[i].risk;
            out_end_t[oi] = in[i].arrival_ms;
            last_t[z] = in[i].arrival_ms;
        } else {
            out[m] = in[i];
            out_end_t[m] = in[i].arrival_ms;
            if (z > (int)ZONE_SAFE) {
                open_idx[z] = m;
                last_t[z] = in[i].arrival_ms;
            }
            m++;
        }
    }
    return m;
}

typedef struct {
    int  cnt[3], miss[3];
    long long sum[3];
    long mx[3];
    long long sum_all;
    long makespan;
} Met;

static void metrics(const SchedEvent *e, const uint32_t *fin, int n, Met *m)
{
    int i;
    memset(m, 0, sizeof(*m));
    for (i = 0; i < n; i++) {
        int z = (int)e[i].zone;
        long lat = (long)(fin[i] - e[i].arrival_ms);
        m->cnt[z]++;
        m->sum[z] += lat;
        m->sum_all += lat;
        if (lat > m->mx[z]) m->mx[z] = lat;
        if ((uint32_t)lat > e[i].deadline_ms) m->miss[z]++;
        if ((long)fin[i] > m->makespan) m->makespan = (long)fin[i];
    }
}

static void run_mode(FILE *fp_main, FILE *fp_legacy, const char *mode_name,
                     unsigned seed, int n_frames, int coalesce, int cpu50_us,
                     const unsigned *loads, int nloads)
{
    int i, li, p;
    const SchedEvent *src_ev = base_ev;
    const uint32_t *src_end = raw_end_base;
    int m = n_frames;

    if (coalesce) {
        m = coalesce_stream(base_ev, n_frames, 25u, coal_ev, coal_end_base);
        src_ev = coal_ev;
        src_end = coal_end_base;
    }

    for (li = 0; li < nloads; li++) {
        unsigned load = loads[li];
        long long work = 0;
        double rho;
        uint32_t fin[MAX_EVENTS];

        for (i = 0; i < m; i++) {
            events[i] = src_ev[i];
            if (cpu50_us) {
                /* Microsecond scale: 110 us per event (MinorCPU 3,667.8 cyc @ 50 MHz * 1.5 RTOS) */
                events[i].arrival_ms  = (uint32_t)(((uint64_t)src_ev[i].arrival_ms * 100000ULL) / load);
                events[i].service_ms  = 110u;
                events[i].deadline_ms = src_ev[i].deadline_ms * 1000u;
            } else {
                uint32_t end_s = (uint32_t)(((uint64_t)src_end[i] * 100u) / load);
                events[i].arrival_ms  = (uint32_t)(((uint64_t)src_ev[i].arrival_ms * 100u) / load);
                events[i].deadline_ms = (end_s + src_ev[i].deadline_ms) - events[i].arrival_ms;
            }
            work += (long long)events[i].service_ms;
        }
        rho = events[m - 1].arrival_ms ? (double)work / (double)events[m - 1].arrival_ms : 0.0;

        for (p = 0; p < NPOL; p++) {
            Met met;
            fast_sim(events, m, p, fin);
            metrics(events, fin, m, &met);
            fprintf(fp_main, "%s,%u,%u,%s,%d,%d,%d,%d,%d,%d,%lld,%ld,%lld,%ld,%lld,%ld,%lld,%ld,%.4f\n",
                    mode_name, seed, load, POL_NAME[p],
                    met.cnt[2], met.cnt[1], met.cnt[0],
                    met.miss[2], met.miss[1], met.miss[0],
                    met.sum[2], met.mx[2], met.sum[1], met.mx[1], met.sum[0], met.mx[0],
                    met.sum_all, met.makespan, rho);
            if (fp_legacy) {
                fprintf(fp_legacy, "%u,%u,%s,%d,%d,%d,%d,%d,%d,%lld,%ld,%lld,%ld,%lld,%ld,%lld,%ld,%.3f\n",
                        seed, load, POL_NAME[p],
                        met.cnt[2], met.cnt[1], met.cnt[0],
                        met.miss[2], met.miss[1], met.miss[0],
                        met.sum[2], met.mx[2], met.sum[1], met.mx[1], met.sum[0], met.mx[0],
                        met.sum_all, met.makespan, rho);
            }
        }
    }
}

/* Bounded 25 ms refractory suppression: emits at first frame, strict unmodified deadline */
static int coalesce_refrac25(const SchedEvent *in, int n, uint32_t win_ms,
                             SchedEvent *out, uint32_t *out_end_t, int *out_risk_inc)
{
    int m = 0, i, risk_inc = 0;
    int has_win[3] = { 0, 0, 0 };
    uint32_t win_start[3] = { 0, 0, 0 };
    uint8_t win_risk[3] = { 0, 0, 0 };

    for (i = 0; i < n; i++) {
        int z = (int)in[i].zone;
        if (z > (int)ZONE_SAFE && has_win[z] &&
            (in[i].arrival_ms - win_start[z]) <= win_ms) {
            if (in[i].risk > win_risk[z]) {
                risk_inc++;
                win_risk[z] = in[i].risk;
            }
        } else {
            out[m] = in[i];
            out_end_t[m] = in[i].arrival_ms;
            if (z > (int)ZONE_SAFE) {
                has_win[z] = 1;
                win_start[z] = in[i].arrival_ms;
                win_risk[z] = in[i].risk;
            }
            m++;
        }
    }
    if (out_risk_inc) *out_risk_inc = risk_inc;
    return m;
}

typedef struct { SchedEvent ev; uint32_t end_t; } LatestPair;
static int cmp_latest_pair(const void *a, const void *b)
{
    const LatestPair *pa = (const LatestPair *)a;
    const LatestPair *pb = (const LatestPair *)b;
    if (pa->ev.arrival_ms != pb->ev.arrival_ms) {
        return (pa->ev.arrival_ms > pb->ev.arrival_ms) - (pa->ev.arrival_ms < pb->ev.arrival_ms);
    }
    return (pa->ev.event_id > pb->ev.event_id) - (pa->ev.event_id < pb->ev.event_id);
}

/* Bounded 25 ms window holding/updating to latest frame inside [win_start, win_start+25], strict deadline */
static int coalesce_latest25(const SchedEvent *in, int n, uint32_t win_ms,
                             SchedEvent *out, uint32_t *out_end_t,
                             double *mean_hold, uint32_t *max_hold)
{
    static LatestPair buf[MAX_EVENTS];
    int m = 0, i;
    int open_idx[3] = { -1, -1, -1 };
    uint32_t win_start[3] = { 0, 0, 0 };
    uint64_t hold_sum = 0;
    uint32_t hold_cnt = 0, hmax = 0;

    for (i = 0; i < n; i++) {
        int z = (int)in[i].zone;
        if (z > (int)ZONE_SAFE && open_idx[z] >= 0 &&
            (in[i].arrival_ms - win_start[z]) <= win_ms) {
            int oi = open_idx[z];
            buf[oi].ev = in[i];
            buf[oi].end_t = in[i].arrival_ms;
        } else {
            if (open_idx[1] >= 0 && z != 1 && (in[i].arrival_ms - win_start[1]) > win_ms) {
                uint32_t hd = buf[open_idx[1]].ev.arrival_ms - win_start[1];
                hold_sum += hd; hold_cnt++; if (hd > hmax) hmax = hd;
                open_idx[1] = -1;
            }
            if (open_idx[2] >= 0 && z != 2 && (in[i].arrival_ms - win_start[2]) > win_ms) {
                uint32_t hd = buf[open_idx[2]].ev.arrival_ms - win_start[2];
                hold_sum += hd; hold_cnt++; if (hd > hmax) hmax = hd;
                open_idx[2] = -1;
            }
            if (z > (int)ZONE_SAFE && open_idx[z] >= 0) {
                uint32_t hd = buf[open_idx[z]].ev.arrival_ms - win_start[z];
                hold_sum += hd; hold_cnt++; if (hd > hmax) hmax = hd;
            }
            buf[m].ev = in[i];
            buf[m].end_t = in[i].arrival_ms;
            if (z > (int)ZONE_SAFE) {
                open_idx[z] = m;
                win_start[z] = in[i].arrival_ms;
            }
            m++;
        }
    }
    for (i = 1; i <= 2; i++) {
        if (open_idx[i] >= 0) {
            uint32_t hd = buf[open_idx[i]].ev.arrival_ms - win_start[i];
            hold_sum += hd; hold_cnt++; if (hd > hmax) hmax = hd;
        }
    }
    qsort(buf, (size_t)m, sizeof(LatestPair), cmp_latest_pair);
    for (i = 0; i < m; i++) {
        out[i] = buf[i].ev;
        out_end_t[i] = buf[i].end_t;
    }
    if (mean_hold) *mean_hold = hold_cnt ? (double)hold_sum / (double)hold_cnt : 0.0;
    if (max_hold)  *max_hold = hmax;
    return m;
}

static int pick_compare_ext(const SchedEvent *e, int i, int j, int pol)
{
    if (j < 0) return 1;
    if (pol == 9) { /* ZONE-LIFO */
        if ((int)e[i].zone != (int)e[j].zone) return (int)e[i].zone > (int)e[j].zone;
    }
    if (e[i].arrival_ms != e[j].arrival_ms) return e[i].arrival_ms > e[j].arrival_ms;
    return e[i].event_id > e[j].event_id;
}

static void fast_sim_ext(const SchedEvent *e, int n, int pol, uint32_t *fin, uint8_t *dropped)
{
    int i;
    memset(dropped, 0, (size_t)n);
    if (pol < 9) {
        fast_sim(e, n, pol, fin);
        return;
    }
    if (pol == 9 || pol == 10) {
        /* ZONE-LIFO (9) and GLOBAL-LIFO (10) */
        static uint8_t done[MAX_EVENTS];
        int done_cnt = 0, next_arr = 0;
        uint32_t t = 0;
        memset(done, 0, (size_t)n);
        while (done_cnt < n) {
            int best = -1;
            while (next_arr < n && e[next_arr].arrival_ms <= t) next_arr++;
            for (i = 0; i < next_arr; i++) {
                if (!done[i] && pick_compare_ext(e, i, best, pol)) best = i;
            }
            if (best < 0) {
                if (next_arr < n) { t = e[next_arr].arrival_ms; continue; }
                break;
            }
            t += e[best].service_ms;
            fin[best] = t;
            done[best] = 1;
            done_cnt++;
        }
        return;
    }
    if (pol == 11) {
        /* DROP-EXPIRED: ZONE-FIFO dropping any ready job whose deadline cannot be met */
        static uint8_t done[MAX_EVENTS];
        int done_cnt = 0, next_arr = 0;
        uint32_t t = 0;
        memset(done, 0, (size_t)n);
        while (done_cnt < n) {
            int best = -1;
            while (next_arr < n && e[next_arr].arrival_ms <= t) next_arr++;
            for (i = 0; i < next_arr; i++) {
                if (!done[i] && t + e[i].service_ms > e[i].arrival_ms + e[i].deadline_ms) {
                    done[i] = 1; dropped[i] = 1; fin[i] = t; done_cnt++;
                }
            }
            for (i = 0; i < next_arr; i++) {
                if (!done[i] && pick_compare(e, i, best, 5, t)) best = i;
            }
            if (best < 0) {
                if (next_arr < n) { t = e[next_arr].arrival_ms; continue; }
                break;
            }
            t += e[best].service_ms;
            fin[best] = t;
            done[best] = 1;
            done_cnt++;
        }
        return;
    }
    {
        /* BOUNDED-Q4 (pol==12, K=4 per zone) or LATEST-SLOT (pol==13, K=1 per zone) */
        int q_cap = (pol == 12) ? 4 : 1;
        static int zq[3][MAX_EVENTS];
        int qh[3] = { 0, 0, 0 }, qt[3] = { 0, 0, 0 };
        int done_cnt = 0, next_arr = 0;
        uint32_t t = 0;
        while (done_cnt < n) {
            int cur = -1, z;
            while (next_arr < n && e[next_arr].arrival_ms <= t) {
                int j = next_arr++;
                int zj = (int)e[j].zone;
                while ((qt[zj] - qh[zj]) >= q_cap) {
                    int old = zq[zj][qh[zj]++];
                    dropped[old] = 1;
                    fin[old] = t;
                    done_cnt++;
                }
                zq[zj][qt[zj]++] = j;
            }
            for (z = 2; z >= 0; z--) {
                if (qh[z] < qt[z]) {
                    cur = zq[z][qh[z]++];
                    break;
                }
            }
            if (cur < 0) {
                if (next_arr < n) { t = e[next_arr].arrival_ms; continue; }
                break;
            }
            t += e[cur].service_ms;
            fin[cur] = t;
            done_cnt++;
        }
    }
}

typedef struct {
    int cnt[3], miss[3], drop[3];
    long long sum[3];
    long mx[3];
    long long sum_all;
    long makespan;
} MetExt;

static void metrics_ext(const SchedEvent *e, const uint32_t *fin, const uint8_t *dropped, int n, MetExt *m)
{
    int i;
    memset(m, 0, sizeof(*m));
    for (i = 0; i < n; i++) {
        int z = (int)e[i].zone;
        m->cnt[z]++;
        if (dropped[i]) {
            m->drop[z]++;
            m->miss[z]++;
        } else {
            long lat = (long)(fin[i] - e[i].arrival_ms);
            m->sum[z] += lat;
            m->sum_all += lat;
            if (lat > m->mx[z]) m->mx[z] = lat;
            if ((uint32_t)lat > e[i].deadline_ms) m->miss[z]++;
            if ((long)fin[i] > m->makespan) m->makespan = (long)fin[i];
        }
    }
}

static int raw_ep[MAX_EVENTS];
static uint32_t ep_t0_base[MAX_EVENTS];

static void run_ext_mode(FILE *fp_ext, FILE *fp_ep, const char *mode_name, unsigned seed,
                         const SchedEvent *src_ev, const uint32_t *src_end, int m,
                         int num_eps, const unsigned *loads, int nloads)
{
    int li, i, p;
    static uint32_t fin[MAX_EVENTS], ep_t0_s[MAX_EVENTS], ep_first_fin[MAX_EVENTS];
    static uint8_t dropped[MAX_EVENTS];

    for (li = 0; li < nloads; li++) {
        unsigned load = loads[li];
        long long work = 0;
        double rho;
        for (i = 0; i < m; i++) {
            uint32_t end_s = (uint32_t)(((uint64_t)src_end[i] * 100u) / load);
            events[i] = src_ev[i];
            events[i].arrival_ms  = (uint32_t)(((uint64_t)src_ev[i].arrival_ms * 100u) / load);
            events[i].deadline_ms = (end_s + src_ev[i].deadline_ms) - events[i].arrival_ms;
            work += (long long)events[i].service_ms;
        }
        if (fp_ep && num_eps > 0) {
            for (i = 0; i < num_eps; i++) {
                ep_t0_s[i] = (uint32_t)(((uint64_t)ep_t0_base[i] * 100u) / load);
            }
        }
        rho = events[m - 1].arrival_ms ? (double)work / (double)events[m - 1].arrival_ms : 0.0;
        for (p = 0; p < NPOL_EXT; p++) {
            MetExt met;
            fast_sim_ext(events, m, p, fin, dropped);
            metrics_ext(events, fin, dropped, m, &met);
            fprintf(fp_ext,
                    "%s,%u,%u,%s,%d,%d,%d,%d,%d,%d,%d,%d,%d,%lld,%ld,%lld,%ld,%lld,%ld,%lld,%ld,%.4f\n",
                    mode_name, seed, load, POL_NAME[p],
                    met.cnt[2], met.cnt[1], met.cnt[0],
                    met.miss[2], met.miss[1], met.miss[0],
                    met.drop[2], met.drop[1], met.drop[0],
                    met.sum[2], met.mx[2], met.sum[1], met.mx[1], met.sum[0], met.mx[0],
                    met.sum_all, met.makespan, rho);
            if (fp_ep && num_eps > 0) {
                int covered = 0, within40 = 0;
                long long d_sum = 0;
                for (i = 0; i < num_eps; i++) ep_first_fin[i] = 0xFFFFFFFFu;
                for (i = 0; i < m; i++) {
                    if (events[i].zone == ZONE_CRITICAL && !dropped[i] &&
                        (fin[i] - events[i].arrival_ms) <= events[i].deadline_ms) {
                        int eid = raw_ep[events[i].event_id];
                        if (eid >= 0 && eid < num_eps && fin[i] < ep_first_fin[eid]) {
                            ep_first_fin[eid] = fin[i];
                        }
                    }
                }
                for (i = 0; i < num_eps; i++) {
                    if (ep_first_fin[i] != 0xFFFFFFFFu) {
                        uint32_t d = (ep_first_fin[i] > ep_t0_s[i]) ? (ep_first_fin[i] - ep_t0_s[i]) : 0u;
                        covered++;
                        d_sum += d;
                        if (d <= 40u) within40++;
                    }
                }
                fprintf(fp_ep, "%s,%u,%u,%s,%d,%d,%d,%lld\n",
                        mode_name, seed, load, POL_NAME[p],
                        num_eps, covered, within40, d_sum);
            }
        }
    }
}

int main(void)
{
    unsigned s;
    int i;
    static const unsigned loads[] = {
        50, 75, 100, 110, 120, 125, 130, 140, 150, 175, 200, 300, 400
    };
    int nloads = (int)(sizeof(loads) / sizeof(loads[0]));
    FILE *fp_all = fopen("results/sweep_all.csv", "w");
    FILE *fp_leg = fopen("results/sweep.csv", "w");
    FILE *fp_det = fopen("results/det.csv", "w");
    FILE *fp_ext = fopen("results/sweep_ext.csv", "w");
    FILE *fp_aud = fopen("results/coalesce_audit.csv", "w");
    FILE *fp_ep  = fopen("results/episode_metrics.csv", "w");

    fprintf(fp_all, "mode,seed,load,policy,crit_n,warn_n,safe_n,crit_miss,warn_miss,safe_miss,"
                    "crit_sum,crit_max,warn_sum,warn_max,safe_sum,safe_max,all_sum,makespan,rho\n");
    fprintf(fp_leg, "seed,load,policy,crit_n,warn_n,safe_n,crit_miss,warn_miss,safe_miss,"
                    "crit_sum,crit_max,warn_sum,warn_max,safe_sum,safe_max,all_sum,makespan,rho\n");
    fprintf(fp_ext, "mode,seed,load,policy,crit_n,warn_n,safe_n,crit_miss,warn_miss,safe_miss,"
                    "crit_drop,warn_drop,safe_drop,crit_sum,crit_max,warn_sum,warn_max,safe_sum,safe_max,all_sum,makespan,rho\n");
    fprintf(fp_aud, "seed,raw_crit,raw_warn,raw_safe,gap_crit,gap_warn,gap_mean_span,gap_max_span,"
                    "gap_mean_dl100,gap_max_dl100,refrac_crit,refrac_warn,refrac_risk_inc,"
                    "latest_crit,latest_warn,latest_mean_hold,latest_max_hold,wc_esc_25ms\n");
    fprintf(fp_ep,  "mode,seed,load,policy,ep_total,ep_covered,ep_within40_t0,ep_delay_sum\n");

    for (s = 1; s <= 101u; s++) {
        unsigned seed = (s == 101u) ? 2024u : s;
        unsigned tp = 0, fp = 0, fn = 0, tn = 0;
        int n;

        /* Part A: N = 40 runs (RAW_40, COAL_40, & strict COAL_40_REFRAC) */
        sensor_init(seed);
        n = sensor_generate_frames(frames, 40);
        for (i = 0; i < n; i++) {
            SourceTask src;
            fusion_process(&frames[i], &fres[i]);
            danger_classify(&frames[i], &fres[i], &dres[i]);
            src = scheduler_source_from_scores(fres[i].us_score, fres[i].prox_score, fres[i].motion_score);
            scheduler_build_event(&base_ev[i], frames[i].event_id, frames[i].timestamp_ms,
                                  dres[i].zone, dres[i].risk_score, fres[i].confidence,
                                  fres[i].est_distance_cm, src);
            raw_end_base[i] = frames[i].timestamp_ms;
            if (fres[i].child_present && frames[i].child_truth) tp++;
            else if (fres[i].child_present) fp++;
            else if (frames[i].child_truth) fn++;
            else tn++;
        }
        fprintf(fp_det, "DET,%u,%u,%u,%u,%u\n", seed, tp, fp, fn, tn);
        run_mode(fp_all, fp_leg, "RAW_40",  seed, n, 0, 0, loads, nloads);
        run_mode(fp_all, NULL,   "COAL_40", seed, n, 1, 0, loads, nloads);
        {
            static SchedEvent ref40_ev[MAX_EVENTS];
            static uint32_t   ref40_end[MAX_EVENTS];
            int mref40 = coalesce_refrac25(base_ev, n, 25u, ref40_ev, ref40_end, NULL);
            run_ext_mode(fp_ext, NULL, "COAL_40_REFRAC", seed, ref40_ev, ref40_end, mref40, 0, loads, nloads);
        }

        /* Part B: N = 1,000 finite long-horizon runs (seeds 1..100) */
        if (seed != 2024u) {
            static SchedEvent ref_ev[MAX_EVENTS], lat_ev[MAX_EVENTS];
            static uint32_t   ref_end[MAX_EVENTS], lat_end[MAX_EVENTS];
            int mgap, mref, mlat, rc_inc = 0, wc_esc = 0;
            double lmean = 0.0;
            uint32_t lmax = 0;
            int raw_c = 0, raw_w = 0, raw_s = 0, gap_c = 0, gap_w = 0, ref_c = 0, ref_w = 0, lat_c = 0, lat_w = 0;
            long long gspan_sum = 0, gspan_max = 0, gdl_sum = 0, gdl_max = 0;
            int last_warn_valid = 0;
            uint32_t last_warn_t = 0;
            int cur_ep = -1, in_ep = 0;
            uint32_t last_crit_t = 0;
            SceneType last_ep_sc = SCENE_COUNT;

            sensor_init(seed);
            n = sensor_generate_frames(frames, 1000);
            for (i = 0; i < n; i++) {
                SourceTask src;
                fusion_process(&frames[i], &fres[i]);
                danger_classify(&frames[i], &fres[i], &dres[i]);
                src = scheduler_source_from_scores(fres[i].us_score, fres[i].prox_score, fres[i].motion_score);
                scheduler_build_event(&base_ev[i], frames[i].event_id, frames[i].timestamp_ms,
                                      dres[i].zone, dres[i].risk_score, fres[i].confidence,
                                      fres[i].est_distance_cm, src);
                raw_end_base[i] = frames[i].timestamp_ms;
                if (dres[i].zone == ZONE_CRITICAL) {
                    raw_c++;
                    if (!in_ep || frames[i].scene != last_ep_sc || (frames[i].timestamp_ms - last_crit_t) > 25u) {
                        cur_ep++;
                        ep_t0_base[cur_ep] = frames[i].timestamp_ms;
                    }
                    raw_ep[i] = cur_ep;
                    in_ep = 1;
                    last_crit_t = frames[i].timestamp_ms;
                    last_ep_sc = frames[i].scene;
                    if (last_warn_valid && (frames[i].timestamp_ms - last_warn_t) <= 25u) wc_esc++;
                } else {
                    raw_ep[i] = -1;
                    in_ep = 0;
                    if (dres[i].zone == ZONE_WARNING) {
                        raw_w++;
                        last_warn_valid = 1;
                        last_warn_t = frames[i].timestamp_ms;
                    } else {
                        raw_s++;
                    }
                }
            }
            int num_eps = cur_ep + 1;
            run_mode(fp_all, NULL, "LONG_RAW",   seed, n, 0, 0, loads, nloads);
            run_mode(fp_all, NULL, "LONG_COAL",  seed, n, 1, 0, loads, nloads);
            run_mode(fp_all, NULL, "CPU50_1000", seed, n, 0, 1, loads, nloads);

            mgap = coalesce_stream(base_ev, n, 25u, coal_ev, coal_end_base);
            for (i = 0; i < mgap; i++) {
                if (coal_ev[i].zone == ZONE_CRITICAL) {
                    long sp = (long)(coal_end_base[i] - coal_ev[i].arrival_ms);
                    long dl = sp + (long)coal_ev[i].deadline_ms;
                    gap_c++; gspan_sum += sp; gdl_sum += dl;
                    if (sp > gspan_max) gspan_max = sp;
                    if (dl > gdl_max) gdl_max = dl;
                } else if (coal_ev[i].zone == ZONE_WARNING) {
                    gap_w++;
                }
            }
            mref = coalesce_refrac25(base_ev, n, 25u, ref_ev, ref_end, &rc_inc);
            for (i = 0; i < mref; i++) {
                if (ref_ev[i].zone == ZONE_CRITICAL) ref_c++;
                else if (ref_ev[i].zone == ZONE_WARNING) ref_w++;
            }
            mlat = coalesce_latest25(base_ev, n, 25u, lat_ev, lat_end, &lmean, &lmax);
            for (i = 0; i < mlat; i++) {
                if (lat_ev[i].zone == ZONE_CRITICAL) lat_c++;
                else if (lat_ev[i].zone == ZONE_WARNING) lat_w++;
            }
            fprintf(fp_aud, "%u,%d,%d,%d,%d,%d,%.2f,%lld,%.2f,%lld,%d,%d,%d,%d,%d,%.2f,%u,%d\n",
                    seed, raw_c, raw_w, raw_s, gap_c, gap_w,
                    gap_c ? (double)gspan_sum / gap_c : 0.0, gspan_max,
                    gap_c ? (double)gdl_sum / gap_c : 0.0, gdl_max,
                    ref_c, ref_w, rc_inc, lat_c, lat_w, lmean, (unsigned)lmax, wc_esc);

            run_ext_mode(fp_ext, fp_ep, "LONG_RAW",      seed, base_ev, raw_end_base,  n,    num_eps, loads, nloads);
            run_ext_mode(fp_ext, fp_ep, "LONG_COAL",     seed, coal_ev, coal_end_base, mgap, num_eps, loads, nloads);
            run_ext_mode(fp_ext, fp_ep, "LONG_REFRAC25", seed, ref_ev,  ref_end,       mref, num_eps, loads, nloads);
            run_ext_mode(fp_ext, fp_ep, "LONG_LATEST25", seed, lat_ev,  lat_end,       mlat, num_eps, loads, nloads);
        }
    }

    fclose(fp_all);
    fclose(fp_leg);
    fclose(fp_det);
    fclose(fp_ext);
    fclose(fp_aud);
    fclose(fp_ep);
    return 0;
}
