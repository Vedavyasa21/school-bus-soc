/* profile_wcet.c - Per-event cycle distribution (min, p50, p95, max WCET) for RISC-V gem5 profiling. */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include "sensor_input.h"
#include "sensor_fusion.h"
#include "danger_detection.h"
#include "priority_scheduler.h"
#include "warning_system.h"

#ifdef GEM5_M5OPS
#include <gem5/m5ops.h>
#define M5_RESET() m5_reset_stats(0, 0)
#define M5_DUMP()  m5_dump_stats(0, 0)
#else
#define M5_RESET() ((void)0)
#define M5_DUMP()  ((void)0)
#endif

static inline uint64_t read_csr_cycles(void)
{
#if defined(__riscv)
    uint64_t c;
    __asm__ volatile ("rdcycle %0" : "=r"(c));
    return c;
#else
    return 0ULL;
#endif
}

static inline uint64_t read_csr_instret(void)
{
#if defined(__riscv)
    uint64_t r;
    __asm__ volatile ("rdinstret %0" : "=r"(r));
    return r;
#else
    return 0ULL;
#endif
}

static int cmp_u64(const void *a, const void *b)
{
    uint64_t va = *(const uint64_t *)a;
    uint64_t vb = *(const uint64_t *)b;
    return (va > vb) - (va < vb);
}

static void print_dist(const char *name, const uint64_t *arr, int n)
{
    static uint64_t tmp[MAX_EVENTS];
    int i;
    uint64_t sum = 0;
    for (i = 0; i < n; i++) {
        tmp[i] = arr[i];
        sum += arr[i];
    }
    qsort(tmp, (size_t)n, sizeof(uint64_t), cmp_u64);
    /* p95 linear / nearest-rank (index = ceil(0.95*n)-1 = 37 for n=40) */
    int i50 = n / 2;
    int i95 = (int)((95 * n + 99) / 100) - 1;
    if (i95 >= n) i95 = n - 1;
    double mean = (double)sum / (double)n;
    printf("%-22s min=%6llu p50=%6llu p95=%6llu max=%6llu mean=%8.1f | us@50MHz_1.5x: mean=%6.2f p95=%6.2f max=%6.2f\n",
           name,
           (unsigned long long)tmp[0],
           (unsigned long long)tmp[i50],
           (unsigned long long)tmp[i95],
           (unsigned long long)tmp[n - 1],
           mean,
           mean / 50.0 * 1.5,
           (double)tmp[i95] / 50.0 * 1.5,
           (double)tmp[n - 1] / 50.0 * 1.5);
}

static SensorFrame    fr[MAX_EVENTS];
static FusionResult   fu[MAX_EVENTS];
static DangerResult   da[MAX_EVENTS];
static SchedEvent     ev[MAX_EVENTS], sv[MAX_EVENTS];
static WarningMessage wm[MAX_EVENTS];
static SchedStats     st;

static uint64_t c_fus[MAX_EVENTS], c_dng[MAX_EVENTS], c_wrn[MAX_EVENTS], c_evt[MAX_EVENTS], c_core[MAX_EVENTS];

int main(int argc, char **argv)
{
    int n = (argc >= 2) ? atoi(argv[1]) : 40;
    uint32_t seed = (argc >= 3) ? (uint32_t)atoi(argv[2]) : 2024u;
    int i;
    uint64_t t0, t1, i0, i1, cyc_inp, ins_inp, cyc_sch, ins_sch;

    if (n <= 0 || n > MAX_EVENTS) n = 40;

    M5_RESET();
    sensor_init(seed);
    t0 = read_csr_cycles(); i0 = read_csr_instret();
    n = sensor_generate_frames(fr, n);
    t1 = read_csr_cycles(); i1 = read_csr_instret();
    cyc_inp = t1 - t0; ins_inp = i1 - i0;

    for (i = 0; i < n; i++) {
        uint64_t a, b, c, d, f;
        SourceTask src;
        a = read_csr_cycles();
        fusion_process(&fr[i], &fu[i]);
        b = read_csr_cycles();
        danger_classify(&fr[i], &fu[i], &da[i]);
        c = read_csr_cycles();
        src = scheduler_source_from_scores(fu[i].us_score, fu[i].prox_score, fu[i].motion_score);
        scheduler_build_event(&ev[i], fr[i].event_id, fr[i].timestamp_ms,
                              da[i].zone, da[i].risk_score, fu[i].confidence,
                              fu[i].est_distance_cm, src);
        d = read_csr_cycles();
        c_fus[i]  = b - a;
        c_dng[i]  = c - b;
        c_core[i] = d - a;
        (void)f;
    }

    t0 = read_csr_cycles(); i0 = read_csr_instret();
    scheduler_run(SCHED_SAFETY_AWARE, ev, n, sv, &st);
    t1 = read_csr_cycles(); i1 = read_csr_instret();
    cyc_sch = t1 - t0; ins_sch = i1 - i0;

    warning_log_reset();
    for (i = 0; i < n; i++) {
        uint64_t w0 = read_csr_cycles();
        warning_generate(sv[i].event_id, sv[i].zone, sv[i].risk,
                         sv[i].confidence, sv[i].distance_cm, &wm[i]);
        warning_log_record(SCHED_SAFETY_AWARE, &sv[i], &wm[i]);
        uint64_t w1 = read_csr_cycles();
        c_wrn[i] = w1 - w0;
        /* Combined single-event path: exact per-event Fusion+Danger+Build+Warn + mean Input/Sched */
        c_evt[i] = c_core[i] + c_wrn[i] + (cyc_inp + cyc_sch) / (uint64_t)n;
    }
    M5_DUMP();

    printf("WCET_PROFILE n=%d seed=%u\n", n, (unsigned)seed);
    printf("Amortized stages: SensorInput=%llu cyc (%llu inst, %.1f/evt) | Sched(SA)=%llu cyc (%llu inst, %.1f/evt)\n",
           (unsigned long long)cyc_inp, (unsigned long long)ins_inp, (double)cyc_inp / n,
           (unsigned long long)cyc_sch, (unsigned long long)ins_sch, (double)cyc_sch / n);
    print_dist("SensorFusion", c_fus, n);
    print_dist("DangerDetect", c_dng, n);
    print_dist("CoreNoSnprintf", c_core, n);
    print_dist("WarningGen", c_wrn, n);
    print_dist("SingleEventFull", c_evt, n);
    return 0;
}
