/* audit_sweeps.c - extra sensitivity runs asked for by the paper audit.
 *
 * Nothing here changes an earlier result: crossing_sweep.c (and through it
 * sweep.c) is included unchanged and every extra run has its own output file.
 * The unmodified setting is always run too, so that each file can be compared
 * with the main results (see verify_audit.py).
 *
 *  results/audit_range.csv     person at 50-150 or 50-250 cm, frame gap floor
 *  results/audit_equipped.csv  per crossing: conflict with and without STOP
 *  results/audit_window.csv    late appearance (1-5 / 1-10 s), 8 / 10 s watch
 *  results/audit_gap.csv       Section 5.3 policies, frame gap floor 0/24/60 ms
 *  results/audit_stopq.csv     Table 26 with the same floors, and STOP alerts
 *                              in their own top class
 */
#define CROSSING_NO_MAIN
#include "crossing_sweep.c"

#define ZONE_STOP ((ZoneLevel)3)     /* one class above ZONE_CRITICAL */

/* ---- (a) detection of the waiting person over the full Table-4 range ----
 * Same draws as confirm_time(); dmax and the smallest frame gap are free.
 * A target beyond 150 cm gives no proximity echo, as in sensor_input.c.
 * *third_ms is the time of the third frame, used as the start time of a person
 * who was not detected. */
static int confirm_time_ext(const CaParams *p, uint32_t seed, int dmax, int gap_min,
                            uint32_t *third_ms)
{
    CaCtx c;
    uint32_t t = 0, k = 0;
    int dist = h_range(seed, 0u, 901u, 50, dmax);

    ca_init(&c, p);
    *third_ms = 0;
    while (t < CHILD_TIMEOUT_MS) {
        SensorFrame f;
        FusionResult r;
        int us, prox, gap;
        k++;
        gap = h_range(seed, k, 902u, 4, 9);
        if (gap < gap_min) gap = gap_min;
        t += (uint32_t)gap;
        if (k == 3u) *third_ms = t;
        us = dist + h_noise(seed, k, 903u, 6);
        if (us < 5) us = 5;
        if (us > US_MAX_RANGE_CM) us = US_MAX_RANGE_CM;
        if (h_range(seed, k, 905u, 0, 99) < 3) us = US_INVALID;
        if (dist > PROX_MAX_RANGE_CM) {
            prox = PROX_MAX_RANGE_CM;
        } else {
            prox = dist + h_noise(seed, k, 906u, 4);
            if (prox < 3) prox = 3;
            if (prox > PROX_MAX_RANGE_CM) prox = PROX_MAX_RANGE_CM;
        }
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

static void range_runs(FILE *fp, const Cfg *g)
{
    static const int dmax[] = { 150, 250 }, gaps[] = { 0, 24, 60 };
    static const char *DN[3] = { "NO-ASSIST", "CHECK-ONCE", "FULL" };
    int sp, i, j, s, e, d;

    for (sp = 0; sp < 2; sp++) {
        seed_base = sp * 100;
        make_episodes(&g->ca);
        for (i = 0; i < 2; i++) for (j = 0; j < 3; j++) {
            for (d = 0; d < 3; d++) {
                long n = 0, det = 0, cft = 0, cft_undet = 0, ab = 0, need = 0;
                for (s = 0; s < N_SEEDS; s++) for (e = 0; e < N_EP; e++) {
                    Episode ep = eps[s][e];
                    uint32_t sd = mix32((uint32_t)(seed_base + s + 1) * 1000u + (uint32_t)e), t3;
                    EpRun o;
                    int64_t rx = -1;
                    n++;
                    ep.confirm_ms = confirm_time_ext(&g->ca, sd, dmax[i], gaps[j], &t3);
                    if (ep.confirm_ms < 0) {
                        /* not detected: the person crosses without any help */
                        o.go_ms = (int)t3; o.abort_ms = -1;
                        if (conflict(&ep, g, &o, -1)) { cft++; cft_undet++; }
                        continue;
                    }
                    det++;
                    run_episode(&ep, g, (Design)d, &o);
                    if (o.abort_ms >= 0) {
                        ab++;
                        rx = (int64_t)o.abort_ms + ABORT_SERVICE_MS + V2V_MS;
                        if (!exposed(&ep, g, &o)) need++;
                    }
                    cft += conflict(&ep, g, &o, rx);
                }
                fprintf(fp, "%s,%d,%d,%s,%ld,%ld,%ld,%ld,%ld,%ld\n", sp ? "heldout" : "design",
                        dmax[i], gaps[j], DN[d], n, det, cft, cft_undet, ab, need);
            }
        }
    }
}

/* ---- (b) vehicles that cannot receive, or do not obey, the STOP message ---- */
static void equipped_runs(FILE *fp, const Cfg *g)
{
    int sp, s, e;
    for (sp = 0; sp < 2; sp++) {
        seed_base = sp * 100;
        make_episodes(&g->ca);
        for (s = 0; s < N_SEEDS; s++) {
            long none = 0, once = 0, with = 0, without = 0;
            for (e = 0; e < N_EP; e++) {
                const Episode *ep = &eps[s][e];
                EpRun a, b, c;
                run_episode(ep, g, D_NOASSIST, &a);
                run_episode(ep, g, D_ONCE, &b);
                run_episode(ep, g, D_FULL, &c);
                none    += conflict(ep, g, &a, -1);
                once    += conflict(ep, g, &b, -1);
                with    += conflict(ep, g, &c, c.abort_ms < 0 ? -1 :
                                    (int64_t)c.abort_ms + ABORT_SERVICE_MS + V2V_MS);
                without += conflict(ep, g, &c, -1);
            }
            fprintf(fp, "%d,%ld,%ld,%ld,%ld\n", seed_base + s + 1, none, once, with, without);
        }
    }
}

/* ---- (e) later appearance of hidden vehicles and a longer watch after GO ---- */
static void run_watch(const Episode *ep, const Cfg *g, uint32_t watch_ms, EpRun *o)
{
    CaCtx c;
    uint32_t t, k = 0;

    o->go_ms = -1; o->abort_ms = -1;
    if (ep->confirm_ms < 0) return;
    ca_init(&c, &g->ca);
    c.state = CA_WAIT;
    for (t = (uint32_t)ep->confirm_ms; t < EP_LIMIT_MS; t += CA_TICK_MS) {
        RadarFrame r;
        CaAction a;
        radar(ep, g, t, ++k, &r);
        a = ca_step(&c, t, &r);
        if (a == CA_ACT_GO) o->go_ms = (int)t;
        if (a == CA_ACT_ABORT) { o->abort_ms = (int)t; return; }
        if (c.state == CA_DONE) {
            if (t - (uint32_t)o->go_ms >= watch_ms) return;
            c.state = CA_CROSSING;            /* keep watching */
        }
    }
}

static void window_runs(FILE *fp, const Cfg *g)
{
    static const int last_s[] = { 5, 10 }, watch_s[] = { 8, 10 };
    int sp, i, j, s, e;
    for (sp = 0; sp < 2; sp++) {
        seed_base = sp * 100;
        for (i = 0; i < 2; i++) {
            make_episodes(&g->ca);
            for (s = 0; s < N_SEEDS; s++) for (e = 0; e < N_EP; e++) {
                Episode *ep = &eps[s][e];
                uint32_t sd = mix32((uint32_t)(seed_base + s + 1) * 1000u + (uint32_t)e), r_e;
                if (ep->veh != 2) continue;
                ep->emerge_ms = (uint32_t)h_range(sd, 0u, 6u, 1000, last_s[i] * 1000);
                r_e           = (uint32_t)h_range(sd, 0u, 7u, 2000, 7000);
                ep->d0_cm     = r_e + (uint32_t)(((uint64_t)ep->v_cms * ep->emerge_ms) / 1000u);
            }
            for (j = 0; j < 2; j++) {
                long none = 0, once = 0, full = 0, noab = 0, ab = 0, need = 0;
                for (s = 0; s < N_SEEDS; s++) for (e = 0; e < N_EP; e++) {
                    const Episode *ep = &eps[s][e];
                    EpRun a, b, c;
                    int64_t rx;
                    run_episode(ep, g, D_NOASSIST, &a);
                    run_episode(ep, g, D_ONCE, &b);
                    run_watch(ep, g, (uint32_t)watch_s[j] * 1000u, &c);
                    none += conflict(ep, g, &a, -1);
                    once += conflict(ep, g, &b, -1);
                    rx = c.abort_ms < 0 ? -1 : (int64_t)c.abort_ms + ABORT_SERVICE_MS + V2V_MS;
                    if (conflict(ep, g, &c, rx)) { full++; if (c.abort_ms < 0) noab++; }
                    if (c.abort_ms >= 0) { ab++; if (!exposed(ep, g, &c)) need++; }
                }
                fprintf(fp, "%s,%d,%d,%ld,%ld,%ld,%ld,%ld,%ld\n", sp ? "heldout" : "design",
                        last_s[i], watch_s[j], none, once, full, noab, ab, need);
            }
        }
    }
}

/* ---- (c, d) slower frames, and STOP alerts in their own class ---- */
static const unsigned A_LOADS[] = { 100, 200, 300, 400 };
#define N_ALOAD ((int)(sizeof(A_LOADS) / sizeof(A_LOADS[0])))

static int build_stream(int seed, uint32_t gap_min)
{
    int i, n;
    uint32_t prev = 0, now = 0;
    sensor_init((uint32_t)seed);
    n = sensor_generate_frames(frames, 1000);
    for (i = 0; i < n; i++) {
        SourceTask src;
        uint32_t gap = frames[i].timestamp_ms - prev;
        prev = frames[i].timestamp_ms;
        now += gap < gap_min ? gap_min : gap;
        fusion_process(&frames[i], &fres[i]);
        danger_classify(&frames[i], &fres[i], &dres[i]);
        src = scheduler_source_from_scores(fres[i].us_score, fres[i].prox_score, fres[i].motion_score);
        scheduler_build_event(&base_ev[i], frames[i].event_id, now,
                              dres[i].zone, dres[i].risk_score, fres[i].confidence,
                              fres[i].est_distance_cm, src);
    }
    return n;
}

static void queue_runs(FILE *fg, FILE *fq, const Cfg *g)
{
    static const uint32_t gaps[] = { 0, 12, 24, 60 };
    static const int pols[] = { 0, 2, 5, 6, 7, 11 };
    static SchedEvent ref_ev[MAX_EVENTS], mix[MAX_EVENTS], st[MAX_EVENTS];
    static uint32_t ref_end[MAX_EVENTS], fin[MAX_EVENTS];
    static uint8_t dropped[MAX_EVENTS];
    int sp, s, gi, md, li, pi, i, e, top;

    for (sp = 0; sp < 2; sp++) {
        seed_base = sp * 100;
        make_episodes(&g->ca);
        for (s = 0; s < N_SEEDS; s++) {
            EpRun runs[N_EP];
            for (e = 0; e < N_EP; e++) run_episode(&eps[s][e], g, D_FULL, &runs[e]);
            for (gi = 0; gi < (int)(sizeof(gaps) / sizeof(gaps[0])); gi++) {
                int n = build_stream(seed_base + s + 1, gaps[gi]);
                int mref = coalesce_refrac25(base_ev, n, 25u, ref_ev, ref_end, NULL);
                for (md = 0; md < 2; md++) {
                    const SchedEvent *src_ev = md ? ref_ev : base_ev;
                    const char *mn = md ? "LONG_REFRAC25" : "LONG_RAW";
                    int m = md ? mref : n;
                    for (li = 0; li < N_ALOAD; li++) {
                        unsigned load = A_LOADS[li];
                        uint32_t horizon;
                        long long work = 0;
                        int tot = 0;
                        for (i = 0; i < m; i++) {
                            st[i] = src_ev[i];
                            st[i].arrival_ms = (uint32_t)(((uint64_t)src_ev[i].arrival_ms * 100u) / load);
                            work += st[i].service_ms;
                        }
                        horizon = st[m - 1].arrival_ms;
                        for (pi = 0; pi < 6; pi++) {           /* background only: Section 5.3 */
                            long cn = 0, cm = 0;
                            memset(fin, 0, sizeof(fin));
                            fast_sim_ext(st, m, pols[pi], fin, dropped);
                            for (i = 0; i < m; i++) {
                                if (st[i].zone != ZONE_CRITICAL) continue;
                                cn++;
                                if (dropped[i] || fin[i] - st[i].arrival_ms > st[i].deadline_ms) cm++;
                            }
                            fprintf(fg, "%s,%u,%d,%u,%s,%ld,%ld,%.4f\n", mn, gaps[gi], seed_base + s + 1,
                                    load, POL_NAME[pols[pi]], cn, cm, (double)work / (double)horizon);
                        }
                        for (top = 0; top < 2; top++) {        /* with STOP alerts: Table 26 */
                            tot = m;
                            memcpy(mix, st, (size_t)m * sizeof(SchedEvent));
                            for (e = 0; e < N_EP; e++) {
                                uint32_t at;
                                if (runs[e].abort_ms < 0) continue;
                                at = (uint32_t)(((uint64_t)eps[s][e].start_frac * horizon) / 1000000u);
                                scheduler_build_event(&mix[tot], 100000u + (uint32_t)e, at,
                                                      ZONE_CRITICAL, 100u, 100u, 0u, SRC_PROXIMITY);
                                if (top) mix[tot].zone = ZONE_STOP;   /* same 9 ms / 40 ms */
                                tot++;
                            }
                            qsort(mix, (size_t)tot, sizeof(SchedEvent), cmp_ev);
                            for (pi = 0; pi < 6; pi++) {
                                long na = 0, miss = 0, drop = 0, cft = 0;
                                if (top && pols[pi] != 5 && pols[pi] != 11) continue;
                                memset(fin, 0, sizeof(fin));
                                fast_sim_ext(mix, tot, pols[pi], fin, dropped);
                                for (i = 0; i < tot; i++) {
                                    long lat;
                                    if (mix[i].event_id < 100000u) continue;
                                    e   = (int)(mix[i].event_id - 100000u);
                                    lat = (long)(fin[i] - mix[i].arrival_ms);
                                    na++;
                                    if (dropped[i]) drop++;
                                    if (dropped[i] || (uint32_t)lat > mix[i].deadline_ms) miss++;
                                    cft += conflict(&eps[s][e], g, &runs[e], dropped[i] ? -1 :
                                                    (int64_t)runs[e].abort_ms + lat + V2V_MS);
                                }
                                fprintf(fq, "%s,%u,%d,%u,%s,%d,%ld,%ld,%ld,%ld\n", mn, gaps[gi],
                                        seed_base + s + 1, load, POL_NAME[pols[pi]], top, na, miss, drop, cft);
                            }
                        }
                    }
                }
            }
        }
    }
}

static FILE *out(const char *name, const char *head)
{
    FILE *f = fopen(name, "w");
    if (!f) { perror(name); exit(1); }
    fprintf(f, "%s\n", head);
    return f;
}

int main(void)
{
    Cfg g;
    FILE *a, *b;

    default_cfg(&g);
    a = out("results/audit_range.csv",
            "split,dmax_cm,gap_min_ms,design,n,detected,conflict,conflict_undetected,aborts,needless");
    range_runs(a, &g);
    fclose(a);
    a = out("results/audit_equipped.csv", "seed,noassist,once,full_all_stop,full_none_stop");
    equipped_runs(a, &g);
    fclose(a);
    a = out("results/audit_window.csv",
            "split,last_appear_s,watch_s,noassist,once,full,full_no_alert,aborts,needless");
    window_runs(a, &g);
    fclose(a);
    a = out("results/audit_gap.csv", "stream,gap_min_ms,seed,load,policy,crit_n,crit_miss,rho");
    b = out("results/audit_stopq.csv",
            "stream,gap_min_ms,seed,load,policy,stop_class,alerts,miss,drop,conflict");
    queue_runs(a, b, &g);
    fclose(a);
    fclose(b);
    return 0;
}
