/* crossing_demo.c - prints five crossings of the simulation step by step.
 * Uses the same crossings, noise and controller as crossing_sweep.c.  Each case
 * is checked against run_episode() before the result is printed.
 */
#define CROSSING_NO_MAIN
#include "crossing_sweep.c"

static void sec(uint32_t ms, const char *what) { printf("[%6.3f s] %s\n", ms / 1000.0, what); }

static void show(int no, const char *title, int seed, int e, const Cfg *g)
{
    const Episode *ep = &eps[seed - 1][e];
    uint32_t t, k = 0, rx, cross = child_cross_ms(ep, &g->ca);
    int go = -1, ab = -1, held = 0;
    EpRun ref;
    CaCtx c;

    printf("--- Case %d: %s (seed %d, crossing %d) ---\n", no, title, seed, e);
    sec((uint32_t)ep->confirm_ms, "person confirmed at the door                 signal: STOP");
    ca_init(&c, &g->ca);
    c.state = CA_WAIT;
    for (t = (uint32_t)ep->confirm_ms; t < EP_LIMIT_MS && c.state != CA_DONE; t += CA_TICK_MS) {
        RadarFrame r;
        uint32_t need = ca_need_ms(&c, t), tta;
        CaAction a;
        radar(ep, g, t, ++k, &r);
        tta = ca_tta_ms(&r);
        a = ca_step(&c, t, &r);
        if (a == CA_ACT_NONE && c.state == CA_WAIT && !held && tta < need) {
            held = 1;
            printf("[%6.3f s] radar: %.1f m, arrives in %.2f s < %.2f s    signal: STOP (hold)\n",
                   t / 1000.0, r.range_cm / 100.0, tta / 1000.0, need / 1000.0);
        } else if (a == CA_ACT_GO) {
            go = (int)t;
            sec(t, held ? "vehicle has passed, road clear               signal: GO"
                        : "road clear for 5 radar ticks                 signal: GO");
        } else if (a == CA_ACT_ABORT) {
            ab = (int)t;
            printf("[%6.3f s] radar: %.1f m, arrives in %.2f s < %.2f s    signal: STOP + V2V STOP\n",
                   t / 1000.0, r.range_cm / 100.0, tta / 1000.0, need / 1000.0);
        }
    }
    run_episode(ep, g, D_FULL, &ref);
    if (ref.go_ms != go || ref.abort_ms != ab) { printf("MISMATCH with run_episode()\n"); exit(1); }

    if (ab >= 0) {
        rx = (uint32_t)ab + ABORT_SERVICE_MS + V2V_MS;
        printf("[%6.3f s] STOP received: %.1f m left, vehicle needs %.1f m to stop\n", rx / 1000.0,
               veh_dist(ep, rx) / 100.0,
               (ep->v_cms * g->tau_v_ms / 1000u + ep->v_cms * ep->v_cms / 1000u) / 100.0);
        if (!exposed(ep, g, &ref))
            printf("RESULT: NEEDLESS STOP (person across at %.2f s, vehicle due at %.2f s)\n\n",
                   (go + cross) / 1000.0, veh_arrival_ms(ep) / 1000.0);
        else
            printf("RESULT: %s\n\n", conflict(ep, g, &ref, rx) ? "CONFLICT (alert came too late)"
                                                               : "vehicle stops, conflict AVOIDED");
    } else {
        printf("RESULT: person across at %.2f s, no conflict\n\n", (go + cross) / 1000.0);
    }
}

int main(void)
{
    Cfg g;
    default_cfg(&g);
    make_episodes(&g.ca);
    printf("CROSSING-ASSIST DEMO: road 6 m, design speed 1.0 m/s, margin 2.0 s\n\n");
    show(1, "road is clear", 1, 1, &g);
    show(2, "vehicle already close", 1, 9, &g);
    show(3, "hidden vehicle appears", 2, 9, &g);
    show(4, "hidden vehicle appears too close", 5, 21, &g);
    show(5, "cautious STOP", 1, 6, &g);
    return 0;
}
