"""Table 27, third audit: person at 50-250 cm AND a limited share of vehicles
that obey STOP.  Counts conflicts directly, with and without STOP reception,
from the Python version of the crossing model, and compares them with the C
results (audit_range.csv).  Also counts what the text says about slower frames
and later vehicles.  Writes results/audit_combined.csv."""
import csv, sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from verify_crossing import mix, hr, episode, controller
from verify_audit import detect, conflict, exposed


def one(seed):
    n = Counter()
    for e in range(24):
        ep, sd = episode(seed, e), mix(seed * 1000 + e)
        t, third = detect(sd, 250, 0)
        if t is None:
            c = conflict(ep, third, None)
            n['obey'] += c; n['ignore'] += c
        else:
            go, ab = controller(ep, t, True)
            n['obey'] += conflict(ep, go, None if ab < 0 else ab + 109)
            n['ignore'] += conflict(ep, go, None)
        for g in (0, 60):                                     # no assistance, 50-150 cm
            t, third = detect(sd, 150, g)
            st = third if t is None else t
            n[f'start{g}'] += st
            n[f'veh{ep["veh"]}_{g}'] += conflict(ep, st, None)
        if ep['veh'] == 2:                                    # hidden vehicle, no assistance
            t, _ = detect(sd, 150, 0)
            for last in (5, 10):
                em = hr(sd, 0, 6, 1000, last * 1000)
                x = dict(ep, em=em, d0=hr(sd, 0, 7, 2000, 7000) + ep['v'] * em // 1000)
                arr, end = x['d0'] * 1000 // x['v'], t + 600000 // x['child']
                n[f'after_{last}'] += arr > end
            n['hidden'] += 1
    return seed, n


if __name__ == '__main__':
    tot = {'design': Counter(), 'heldout': Counter()}
    with ProcessPoolExecutor(8) as ex:
        for s, n in ex.map(one, range(1, 201), chunksize=5):
            tot['design' if s <= 100 else 'heldout'].update(n)
    ref = {(r['split'], r['dmax_cm'], r['gap_min_ms'], r['design']): int(r['conflict']) for r in csv.DictReader(open('results/audit_range.csv'))}
    ok = True
    with open('results/audit_combined.csv', 'w', newline='\n') as f:
        f.write('split,all_obey,none_obeys,start_ms_4_9,start_ms_60,hidden,after_crossing_1_5s,after_crossing_1_10s\n')
        for sp, n in tot.items():
            f.write(f"{sp},{n['obey']},{n['ignore']},{n['start0'] / 2400:.1f},{n['start60'] / 2400:.1f},{n['hidden']},{n['after_5']},{n['after_10']}\n")
            ok &= n['obey'] == ref[sp, '250', '0', 'FULL'] and n['ignore'] == ref[sp, '250', '0', 'CHECK-ONCE']
            ok &= sum(n[f'veh{v}_0'] for v in (0, 1, 2)) == ref[sp, '150', '0', 'NO-ASSIST'] and sum(n[f'veh{v}_60'] for v in (0, 1, 2)) == ref[sp, '150', '60', 'NO-ASSIST']
            print(sp, dict(n))
    print('COMBINED CASE MATCHES' if ok else 'CHECK FAILED')
    sys.exit(not ok)
