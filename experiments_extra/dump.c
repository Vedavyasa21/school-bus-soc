/* dump.c - writes per-frame detection data (100 seeds), per-event latencies for seed 2024,
 * and verifies safety invariants P1-P4 via explicit runtime assert() checks.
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
static SchedEvent   ev[MAX_EVENTS], sv[MAX_EVENTS];
static SchedStats   st;

int main(int argc, char **argv)
{
    FILE *f1, *f2;
    unsigned s;
    int i, j, k, p = 0, n = 40;
    unsigned long verified_frames = 0;
    static int lat[6][MAX_EVENTS];
    unsigned loads[2] = { 100, 400 };
    int li;

    if (argc < 3) return 1;
    f1 = fopen(argv[1], "w");
    f2 = fopen(argv[2], "w");
    fprintf(f1, "seed,id,scene,truth,present,conf,dist,us,pr,mo,zone,risk\n");
    fprintf(f2, "id,scene,us,pr,mo,conf,det,tru,dist,zone,risk,fifo100,fixed100,sa100,fifo400,fixed400,sa400\n");

    for (s = 1; s <= 101; s++) {
        unsigned seed = (s == 101) ? 2024u : s;
        sensor_init(seed);
        n = sensor_generate_frames(fr, 40);
        for (i = 0; i < n; i++) {
            SourceTask src;
            int both_close, v_cms, d_stop, crit_cm, pv;
            fusion_process(&fr[i], &fu[i]);
            danger_classify(&fr[i], &fu[i], &da[i]);
            src = scheduler_source_from_scores(fu[i].us_score, fu[i].prox_score, fu[i].motion_score);
            scheduler_build_event(&ev[i], fr[i].event_id, fr[i].timestamp_ms,
                                  da[i].zone, da[i].risk_score, fu[i].confidence,
                                  fu[i].est_distance_cm, src);

            /* P4: stationary dual-sensor close check & single-sensor motionless suppression */
            both_close = (fr[i].ultrasonic_cm != US_INVALID &&
                          fr[i].ultrasonic_cm < US_MAX_RANGE_CM &&
                          fr[i].proximity_cm < PROX_MAX_RANGE_CM &&
                          fu[i].est_distance_cm <= FUSION_BOTH_CLOSE_CM);
            assert(fu[i].child_present ==
                   (uint8_t)(fu[i].confidence >= FUSION_PRESENT_CONF &&
                             (fu[i].motion_score >= FUSION_MIN_MOTION_SCORE || both_close)));
            if (!both_close && fu[i].motion_score < FUSION_MIN_MOTION_SCORE) {
                assert(fu[i].child_present == 0);
            }

            /* P3: risk score bounded inside its danger-zone band + exact zone geometry */
            if (da[i].zone == ZONE_SAFE) {
                assert(da[i].risk_score <= 34);
            } else if (da[i].zone == ZONE_WARNING) {
                assert(da[i].risk_score >= 35 && da[i].risk_score <= 69);
            } else {
                assert(da[i].zone == ZONE_CRITICAL);
                assert(da[i].risk_score >= 70 && da[i].risk_score <= 100);
            }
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

            /* P1 & P2 priority-key bounds */
            pv = scheduler_priority_value(SCHED_SAFETY_AWARE, &ev[i], ev[i].arrival_ms);
            if (da[i].zone == ZONE_CRITICAL) assert(pv >= 2000);
            else if (da[i].zone == ZONE_WARNING) assert(pv >= 1000 && pv < 2000);
            else assert(pv >= 0 && pv < 1000);
            if (da[i].zone == ZONE_SAFE) {
                int pv_aged = scheduler_priority_value(SCHED_SAFETY_AWARE, &ev[i],
                                                       ev[i].arrival_ms + 10000u);
                assert(pv_aged >= 1000 && pv_aged < 2000); /* P2: aged SAFE never reaches CRITICAL */
            }
            verified_frames++;

            if (seed != 2024u) {
                fprintf(f1, "%u,%d,%s,%d,%d,%d,%d,%d,%d,%d,%s,%d\n",
                        seed, i, sensor_scene_name(fr[i].scene),
                        fr[i].child_truth, fu[i].child_present, fu[i].confidence,
                        fu[i].est_distance_cm, fr[i].ultrasonic_cm, fr[i].proximity_cm,
                        fr[i].motion_level, danger_zone_name(da[i].zone), da[i].risk_score);
            }
        }
        if (seed == 2024u) {
            for (li = 0; li < 2; li++) {
                SchedEvent sc[MAX_EVENTS];
                for (i = 0; i < n; i++) {
                    sc[i] = ev[i];
                    sc[i].arrival_ms = (uint32_t)(((uint64_t)ev[i].arrival_ms * 100u) / loads[li]);
                }
                for (p = 0; p < 3; p++) {
                    scheduler_run((SchedPolicy)p, sc, n, sv, &st);
                    for (i = 0; i < n; i++) {
                        lat[li * 3 + p][sv[i].event_id] = (int)(sv[i].finish_ms - sv[i].arrival_ms);
                    }
                    if ((SchedPolicy)p == SCHED_SAFETY_AWARE) {
                        /* P1 runtime invariant: no ready CRITICAL waits behind non-CRITICAL dispatch */
                        for (k = 0; k < n; k++) {
                            if (sv[k].zone < ZONE_CRITICAL) {
                                for (j = 0; j < n; j++) {
                                    if (sv[j].zone == ZONE_CRITICAL &&
                                        sv[j].arrival_ms <= sv[k].start_ms) {
                                        assert(sv[j].start_ms < sv[k].start_ms);
                                    }
                                }
                            }
                        }
                    }
                }
            }
            for (i = 0; i < n; i++) {
                fprintf(f2, "%d,%s,%d,%d,%d,%d,%s,%s,%d,%s,%d,%d,%d,%d,%d,%d,%d\n",
                        i, sensor_scene_name(fr[i].scene),
                        fr[i].ultrasonic_cm, fr[i].proximity_cm, fr[i].motion_level,
                        fu[i].confidence,
                        fu[i].child_present ? "YES" : "no",
                        fr[i].child_truth ? "YES" : "no",
                        fu[i].est_distance_cm, danger_zone_name(da[i].zone), da[i].risk_score,
                        lat[0][i], lat[1][i], lat[2][i], lat[3][i], lat[4][i], lat[5][i]);
            }
        }
    }
    fclose(f1);
    fclose(f2);
    fprintf(stderr, "[ASSERT] P1-P4 verified across %lu frames & Safety-Aware schedules.\n", verified_frames);
    (void)p;
    return 0;
}
