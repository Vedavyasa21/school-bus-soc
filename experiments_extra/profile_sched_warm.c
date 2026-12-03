/* profile_sched_warm.c - Reviewer round 2 (M9).
 * Re-measures the scheduler stage of Table 22 with warm caches.
 * Same inputs as src/profile_stages.c (seed 2024, n = 40). For each policy the
 * scheduler is first run once unmeasured (warm-up), then measured over REPS
 * repetitions; policies are measured in forward and in reverse order so that
 * any residual ordering effect is visible. Only rdcycle/rdinstret are used.
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include "sensor_input.h"
#include "sensor_fusion.h"
#include "danger_detection.h"
#include "priority_scheduler.h"

#define REPS 5

static inline uint64_t read_cycles(void)
{
#if defined(__riscv)
    uint64_t c; __asm__ volatile ("rdcycle %0" : "=r"(c)); return c;
#else
    return 0;
#endif
}
static inline uint64_t read_instret(void)
{
#if defined(__riscv)
    uint64_t c; __asm__ volatile ("rdinstret %0" : "=r"(c)); return c;
#else
    return 0;
#endif
}

static SensorFrame  frames[MAX_EVENTS];
static FusionResult fres[MAX_EVENTS];
static DangerResult dres[MAX_EVENTS];
static SchedEvent   events[MAX_EVENTS], served[MAX_EVENTS];
static SchedStats   stats;

int main(int argc, char **argv)
{
    int n = 40, i, p, r, pass;
    unsigned seed = 2024u;
    uint64_t cold_c[SCHED_POLICY_COUNT], cold_i[SCHED_POLICY_COUNT];
    uint64_t warm_c[2][SCHED_POLICY_COUNT], warm_i[2][SCHED_POLICY_COUNT];

    if (argc > 1) n = atoi(argv[1]);
    if (argc > 2) seed = (unsigned)strtoul(argv[2], NULL, 10);
    if (n < 1) n = 1;
    if (n > MAX_EVENTS) n = MAX_EVENTS;

    sensor_init((uint32_t)seed);
    n = sensor_generate_frames(frames, n);
    for (i = 0; i < n; i++) {
        SourceTask src;
        fusion_process(&frames[i], &fres[i]);
        danger_classify(&frames[i], &fres[i], &dres[i]);
        src = scheduler_source_from_scores(fres[i].us_score, fres[i].prox_score, fres[i].motion_score);
        scheduler_build_event(&events[i], frames[i].event_id, frames[i].timestamp_ms,
                              dres[i].zone, dres[i].risk_score, fres[i].confidence,
                              fres[i].est_distance_cm, src);
    }

    /* Cold: first call of each policy, in the original order (as in profile_stages.c) */
    for (p = 0; p < (int)SCHED_POLICY_COUNT; p++) {
        uint64_t c0 = read_cycles(), i0 = read_instret();
        scheduler_run((SchedPolicy)p, events, n, served, &stats);
        cold_c[p] = read_cycles() - c0;
        cold_i[p] = read_instret() - i0;
    }

    /* Warm: forward (pass 0) and reverse (pass 1) order, warm-up call then REPS measured calls */
    for (pass = 0; pass < 2; pass++) {
        int k;
        for (k = 0; k < (int)SCHED_POLICY_COUNT; k++) {
            uint64_t c0, i0;
            p = pass ? (int)SCHED_POLICY_COUNT - 1 - k : k;
            scheduler_run((SchedPolicy)p, events, n, served, &stats);
            c0 = read_cycles(); i0 = read_instret();
            for (r = 0; r < REPS; r++) scheduler_run((SchedPolicy)p, events, n, served, &stats);
            warm_c[pass][p] = (read_cycles() - c0) / REPS;
            warm_i[pass][p] = (read_instret() - i0) / REPS;
        }
    }

    printf("policy,cold_cycles,cold_insts,warm_fwd_cycles,warm_rev_cycles,warm_insts,warm_cyc_per_evt\n");
    for (p = 0; p < (int)SCHED_POLICY_COUNT; p++) {
        printf("%s,%llu,%llu,%llu,%llu,%llu,%.1f\n", scheduler_policy_name((SchedPolicy)p),
               (unsigned long long)cold_c[p], (unsigned long long)cold_i[p],
               (unsigned long long)warm_c[0][p], (unsigned long long)warm_c[1][p],
               (unsigned long long)warm_i[0][p],
               (double)(warm_c[0][p] + warm_c[1][p]) / 2.0 / (double)n);
    }
    return 0;
}
