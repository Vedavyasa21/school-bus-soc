/* profile_crossing.c - gem5 cycle profile of the crossing-assist stage.
 *
 * 40 episodes x 200 radar ticks = 8,000 calls of ca_step().  Radar frames are
 * generated before the measured region; nothing is printed inside it.
 *   pass 1: whole loop, one rdcycle pair          -> mean cycles per tick
 *   pass 2: one rdcycle pair around every call    -> median / p99 / max
 * The empty-pair cost of rdcycle is measured and printed, not subtracted.
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include "sensor_input.h"
#include "crossing_assist.h"

#define N_EP 40
#define N_TK 200

static inline uint64_t rdcyc(void)
{
#if defined(__riscv)
    uint64_t c;
    __asm__ volatile ("rdcycle %0" : "=r"(c));
    return c;
#else
    return 0;
#endif
}
static inline uint64_t rdins(void)
{
#if defined(__riscv)
    uint64_t c;
    __asm__ volatile ("rdinstret %0" : "=r"(c));
    return c;
#else
    return 0;
#endif
}

static RadarFrame rf[N_EP][N_TK];
static uint64_t   lat[N_EP * N_TK];

static int cmp_u64(const void *a, const void *b)
{
    uint64_t x = *(const uint64_t *)a, y = *(const uint64_t *)b;
    return (x > y) - (x < y);
}

static void make_frames(void)
{
    int e, k;
    sensor_init(2024u);
    for (e = 0; e < N_EP; e++) {
        int32_t v = (int32_t)sensor_rand_range(555u, 1388u);
        int32_t d = (int32_t)sensor_rand_range(3000u, 15000u);
        int veh   = sensor_rand_range(0u, 99u) < 70u;
        for (k = 0; k < N_TK; k++) {
            int32_t r = d - (v * k * (int32_t)CA_TICK_MS) / 1000;
            rf[e][k].valid       = (uint8_t)(veh && r >= 0 && sensor_rand_range(0u, 99u) >= 5u);
            rf[e][k].range_cm    = (uint32_t)(r > 0 ? r : 0);
            rf[e][k].closing_cms = v;
        }
    }
}

static unsigned run_all(int each)
{
    CaParams p;
    unsigned acts = 0;
    int e, k;
    ca_default_params(&p);
    for (e = 0; e < N_EP; e++) {
        CaCtx c;
        ca_init(&c, &p);
        c.state = CA_WAIT;
        for (k = 0; k < N_TK; k++) {
            if (each) {
                uint64_t t0 = rdcyc();
                acts += (unsigned)ca_step(&c, (uint32_t)k * CA_TICK_MS, &rf[e][k]);
                lat[e * N_TK + k] = rdcyc() - t0;
            } else {
                acts += (unsigned)ca_step(&c, (uint32_t)k * CA_TICK_MS, &rf[e][k]);
            }
        }
    }
    return acts;
}

int main(void)
{
    uint64_t c0, c1, i0, i1, e0, e1;
    unsigned a1, a2;
    const int n = N_EP * N_TK;

    make_frames();
    c0 = rdcyc(); i0 = rdins();
    a1 = run_all(0);
    i1 = rdins(); c1 = rdcyc();
    a2 = run_all(1);
    e0 = rdcyc(); e1 = rdcyc();
    qsort(lat, (size_t)n, sizeof(lat[0]), cmp_u64);
    printf("CA_PROFILE ticks=%d cycles=%llu insts=%llu cyc_per_tick=%.2f\n", n,
           (unsigned long long)(c1 - c0), (unsigned long long)(i1 - i0),
           (double)(c1 - c0) / n);
    printf("CA_TICK median=%llu p99=%llu max=%llu rdcycle_pair=%llu acts=%u/%u\n",
           (unsigned long long)lat[n / 2], (unsigned long long)lat[(n * 99) / 100],
           (unsigned long long)lat[n - 1], (unsigned long long)(e1 - e0), a1, a2);
    return 0;
}
