/* dump_holdout.c - Reviewer round 2 (m1, m8).
 * Applies the per-frame P2-P4 runtime assertions of dump.c to the design seeds (1-100),
 * seed 2024 and the held-out seeds (101-200), i.e. 8,040 frames, and writes the
 * held-out frames to a CSV with the same columns as results/frames.csv.
 */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include "sensor_input.h"
#include "sensor_fusion.h"
#include "danger_detection.h"
#include "priority_scheduler.h"

static SensorFrame  fr[MAX_EVENTS];
static FusionResult fu[MAX_EVENTS];
static DangerResult da[MAX_EVENTS];
static SchedEvent   ev[MAX_EVENTS];

static void check_frame(int i)
{
    int both_close, v_cms, d_stop, crit_cm, pv;
    both_close = (fr[i].ultrasonic_cm != US_INVALID &&
                  fr[i].ultrasonic_cm < US_MAX_RANGE_CM &&
                  fr[i].proximity_cm < PROX_MAX_RANGE_CM &&
                  fu[i].est_distance_cm <= FUSION_BOTH_CLOSE_CM);
    /* P4 */
    assert(fu[i].child_present ==
           (uint8_t)(fu[i].confidence >= FUSION_PRESENT_CONF &&
                     (fu[i].motion_score >= FUSION_MIN_MOTION_SCORE || both_close)));
    /* P3 */
    if (da[i].zone == ZONE_SAFE) assert(da[i].risk_score <= 34);
    else if (da[i].zone == ZONE_WARNING) assert(da[i].risk_score >= 35 && da[i].risk_score <= 69);
    else assert(da[i].risk_score >= 70 && da[i].risk_score <= 100);
    v_cms = ((int)fr[i].bus_speed_kmh * 1000) / 36;
    d_stop = (v_cms * 4) / 10 + (v_cms * v_cms) / 1000;
    crit_cm = CRITICAL_BASE_CM;
    if (fr[i].door_open || fr[i].bus_speed_kmh > 0) {
        crit_cm = CRITICAL_BASE_CM + d_stop;
        if (crit_cm < CRITICAL_DOOR_CM) crit_cm = CRITICAL_DOOR_CM;
    }
    if (fu[i].child_present) {
        if ((int)fu[i].est_distance_cm <= crit_cm) assert(da[i].zone == ZONE_CRITICAL);
        else if ((int)fu[i].est_distance_cm <= WARNING_ZONE_CM) assert(da[i].zone == ZONE_WARNING);
        else assert(da[i].zone == ZONE_SAFE);
    } else {
        assert(da[i].zone == ZONE_SAFE);
    }
    /* P1/P2 priority-key bounds */
    pv = scheduler_priority_value(SCHED_SAFETY_AWARE, &ev[i], ev[i].arrival_ms);
    if (da[i].zone == ZONE_CRITICAL) assert(pv >= 2000);
    else if (da[i].zone == ZONE_WARNING) assert(pv >= 1000 && pv < 2000);
    else {
        assert(pv >= 0 && pv < 1000);
        pv = scheduler_priority_value(SCHED_SAFETY_AWARE, &ev[i], ev[i].arrival_ms + 10000u);
        assert(pv >= 1000 && pv < 2000);
    }
}

int main(int argc, char **argv)
{
    FILE *f;
    unsigned s;
    unsigned long verified = 0, verified_ho = 0;
    int i, n;

    if (argc < 2) return 1;
    f = fopen(argv[1], "w");
    if (!f) { perror(argv[1]); return 1; }
    fprintf(f, "seed,id,scene,truth,present,conf,dist,us,pr,mo,zone,risk\n");

    for (s = 1; s <= 201u; s++) {
        unsigned seed = (s == 201u) ? 2024u : s;
        sensor_init(seed);
        n = sensor_generate_frames(fr, 40);
        for (i = 0; i < n; i++) {
            SourceTask src;
            fusion_process(&fr[i], &fu[i]);
            danger_classify(&fr[i], &fu[i], &da[i]);
            src = scheduler_source_from_scores(fu[i].us_score, fu[i].prox_score, fu[i].motion_score);
            scheduler_build_event(&ev[i], fr[i].event_id, fr[i].timestamp_ms,
                                  da[i].zone, da[i].risk_score, fu[i].confidence,
                                  fu[i].est_distance_cm, src);
            check_frame(i);
            verified++;
            if (seed >= 101u && seed <= 200u) {
                verified_ho++;
                fprintf(f, "%u,%d,%s,%d,%d,%d,%d,%d,%d,%d,%s,%d\n",
                        seed, i, sensor_scene_name(fr[i].scene),
                        fr[i].child_truth, fu[i].child_present, fu[i].confidence,
                        fu[i].est_distance_cm, fr[i].ultrasonic_cm, fr[i].proximity_cm,
                        fr[i].motion_level, danger_zone_name(da[i].zone), da[i].risk_score);
            }
        }
    }
    fclose(f);
    fprintf(stderr, "[ASSERT] P2-P4 per-frame checks passed on %lu frames (%lu held-out).\n",
            verified, verified_ho);
    return 0;
}
