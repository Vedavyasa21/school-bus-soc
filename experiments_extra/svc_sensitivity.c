/* svc_sensitivity.c - Service-time sensitivity sweep (reviewer round 2, item M7).
 *
 * Re-runs the 14-policy LONG_RAW and LONG_REFRAC25 (bounded 25 ms, strict 40 ms
 * deadline) experiments with the assumed SAFE/WARNING/CRITICAL service times
 * scaled by 0.7x, 1.0x and 1.3x (i.e. 2.1/4.2/6.3, 3/6/9 and 3.9/7.8/11.7 ms).
 * Deadlines (300/100/40 ms), the 25 ms window, the 250 ms aging limit and the
 * arrival process are unchanged.
 *
 * The harness reuses sweep.c unchanged.  Time is expressed in units of 0.1 ms
 * so that the +/-30 % service times stay integral; the aging limit is rescaled
 * to the same unit below.  Output: results/svc_sensitivity.csv (same columns
 * as sweep_ext.csv; the mode column carries the scale, e.g. LONG_RAW@1.3).
 */
#include "priority_scheduler.h"
#undef  STARVATION_LIMIT_MS
#define STARVATION_LIMIT_MS 2500u          /* 250 ms expressed in 0.1 ms units */
#define main sweep_main_unused
#include "sweep.c"
#undef main

int main(void)
{
    static const unsigned loads[] = { 50, 75, 100, 125, 150, 200, 300, 400 };
    static const unsigned scale_pct[] = { 70, 100, 130 };
    static const char *scale_lbl[] = { "0.7", "1.0", "1.3" };
    static SchedEvent ref_ev[MAX_EVENTS];
    static uint32_t   ref_end[MAX_EVENTS];
    int nloads = (int)(sizeof(loads) / sizeof(loads[0]));
    FILE *fp = fopen("results/svc_sensitivity.csv", "w");
    unsigned seed;
    int i, k;

    if (!fp) { perror("results/svc_sensitivity.csv"); return 1; }
    fprintf(fp, "mode,seed,load,policy,crit_n,warn_n,safe_n,crit_miss,warn_miss,safe_miss,"
                "crit_drop,warn_drop,safe_drop,crit_sum,crit_max,warn_sum,warn_max,safe_sum,safe_max,"
                "all_sum,makespan,rho\n");

    for (seed = 1u; seed <= 100u; seed++) {
        int n;
        static SchedEvent nominal[MAX_EVENTS];

        sensor_init(seed);
        n = sensor_generate_frames(frames, 1000);
        for (i = 0; i < n; i++) {
            SourceTask src;
            fusion_process(&frames[i], &fres[i]);
            danger_classify(&frames[i], &fres[i], &dres[i]);
            src = scheduler_source_from_scores(fres[i].us_score, fres[i].prox_score, fres[i].motion_score);
            scheduler_build_event(&nominal[i], frames[i].event_id, frames[i].timestamp_ms,
                                  dres[i].zone, dres[i].risk_score, fres[i].confidence,
                                  fres[i].est_distance_cm, src);
        }

        for (k = 0; k < 3; k++) {
            char mode[32];
            int mref;
            for (i = 0; i < n; i++) {
                base_ev[i] = nominal[i];
                base_ev[i].arrival_ms  = nominal[i].arrival_ms * 10u;
                base_ev[i].deadline_ms = nominal[i].deadline_ms * 10u;
                base_ev[i].service_ms  = (nominal[i].service_ms * 10u * scale_pct[k]) / 100u;
                raw_end_base[i] = base_ev[i].arrival_ms;
            }
            snprintf(mode, sizeof(mode), "LONG_RAW@%s", scale_lbl[k]);
            run_ext_mode(fp, NULL, mode, seed, base_ev, raw_end_base, n, 0, loads, nloads);

            mref = coalesce_refrac25(base_ev, n, 250u, ref_ev, ref_end, NULL);
            snprintf(mode, sizeof(mode), "LONG_REFRAC25@%s", scale_lbl[k]);
            run_ext_mode(fp, NULL, mode, seed, ref_ev, ref_end, mref, 0, loads, nloads);
        }
    }
    fclose(fp);
    return 0;
}
