"""Checks crossing_sweep.c with a separate Python version.

Writes the crossing values, radar noise, controller and conflict rule again
in Python (no C code shared) and compares every episode with episodes.csv.
Then checks the scheduler CSV against episodes.csv and the paper's own sweep.
Exit code 0 only when everything matches.
"""
import csv, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

M = 0xFFFFFFFF


def mix(x):
    x = (x + 0x9E3779B9) & M
    x = ((x ^ (x >> 16)) * 0x85EBCA6B) & M
    x = ((x ^ (x >> 13)) * 0xC2B2AE35) & M
    return x ^ (x >> 16)


def hu(s, k, c):
    return mix((mix(s ^ ((k * 2654435761) & M)) + ((c * 40503) & M)) & M)


def hr(s, k, c, lo, hi):
    return lo + hu(s, k, c) % (hi - lo + 1)


def tri(s, k, c, a):
    return (hr(s, k, c, 0, 2 * a) + hr(s, k, c + 1, 0, 2 * a)) // 2 - a


def episode(seed, e):
    sd = mix(seed * 1000 + e)
    cls = hr(sd, 0, 1, 0, 99)
    v = hr(sd, 0, 2, 20, 50) * 1000 // 36
    child = hr(sd, 0, 3, 60, 160)
    veh, d0, em = 0, 0, 0
    if 30 <= cls < 70:
        veh, d0 = 1, hr(sd, 0, 5, 3000, 15000)
    elif cls >= 70:
        veh, em = 2, hr(sd, 0, 6, 1000, 5000)
        d0 = hr(sd, 0, 7, 2000, 7000) + v * em // 1000
    return dict(ns=mix(sd ^ 0xA5A5A5A5), veh=veh, v=v, child=child, d0=d0, em=em)


def controller(ep, t0, full, rmax=15000, drop=5):
    """GO: 5 clear ticks; ABORT: 2 threat ticks; need = time left + 2 s."""
    clear = threat_n = 0
    go = last = None
    t, k = t0, 0
    while t < 60000:
        k += 1
        tta = None
        seen = False
        d = ep['d0'] - ep['v'] * t // 1000
        if ep['veh'] and t >= ep['em'] and 0 <= d <= rmax and hr(ep['ns'], k, 10, 0, 99) >= drop:
            seen = True
            rng = max(0, d + tri(ep['ns'], k, 11, 100 + d // 50))
            tta = rng * 1000 // (ep['v'] + tri(ep['ns'], k, 13, 42))
        need = 8000 if go is None else max(0, 6000 - (t - go)) + 2000
        thr = tta is not None and tta < need
        if go is None:
            if thr:
                clear, last = 0, t
            elif not seen and last is not None and t - last < 500:
                clear = 0
            else:
                clear += 1
            if clear == 5:
                go = t
                if not full:
                    return go, -1
        else:
            if thr:
                threat_n += 1
            elif seen:
                threat_n = 0
            if threat_n == 2:
                return go, t
            if t - go >= 8000:
                return go, -1
        t += 20
    return (-1 if go is None else go), -1


def check(rows):
    bad = []
    for r in rows:
        r = {k: int(x) for k, x in r.items()}
        ep = episode(r['seed'], r['ep'])
        exp = [ep['veh'], ep['v'], ep['d0'], ep['em'], ep['child']]
        got = [r[k] for k in ('veh', 'v_cms', 'd0_cm', 'emerge_ms', 'child_cms')]
        t0 = r['confirm_ms']
        go1, _ = controller(ep, t0, False)
        go, ab = controller(ep, t0, True)
        cross = 600 * 1000 // ep['child']
        arr = ep['d0'] * 1000 // ep['v'] if ep['veh'] else -1
        ex = [int(bool(ep['veh']) and g <= arr <= g + cross) for g in (t0, go1, go)]
        cf = ex[2]
        if cf and ab >= 0:
            rx = ab + 9 + 100
            dist = ep['d0'] - ep['v'] * rx // 1000
            stop = ep['v'] * 1000 // 1000 + ep['v'] ** 2 // 1000
            cf = int(dist < stop)
        exp += [arr, cross, t0, go1, go, ab] + ex + [cf]
        got += [r[k] for k in ('arrival_ms', 'cross_ms', 'go_noassist', 'go_once', 'go_full',
                               'abort_full', 'exp_noassist', 'exp_once', 'exp_full', 'cft_full')]
        if exp != got:
            bad.append((r['seed'], r['ep'], exp, got))
    return bad


def main():
    rows = list(csv.DictReader(open('results/episodes.csv')))
    chunks = [rows[i::8] for i in range(8)]
    with ProcessPoolExecutor(4) as ex:
        bad = sum(ex.map(check, chunks), [])
    print(f'episodes compared: {len(rows)}, mismatches: {len(bad)}')
    for b in bad[:5]:
        print('  ', b)

    ok = not bad
    ab, cf = defaultdict(int), defaultdict(int)
    for r in rows:
        ab[int(r['seed'])] += int(r['abort_full']) >= 0
        cf[int(r['seed'])] += int(r['cft_full'])
    ref = {}
    for r in csv.DictReader(open('../experiments_extra/results/sweep_ext.csv')):
        if r['mode'] in ('LONG_RAW', 'LONG_REFRAC25'):
            ref[(r['mode'], int(r['seed']))] = int(r['crit_n'])
    e1 = e2 = n = nref = 0
    for r in csv.DictReader(open('results/scheduler_sweep.csv')):
        s = int(r['seed'])
        n += 1
        # alerts injected / no-queue conflicts (conflicts with an alert) per seed
        e1 += int(r['alerts']) != ab[s] or int(r['conflict_noqueue']) != cf[s]
        if (r['stream'], s) in ref:
            nref += 1
            e2 += int(r['bg_crit']) != ref[(r['stream'], s)]
    print(f'scheduler rows: {n}, alert/conflict mismatches vs episodes.csv: {e1}')
    print(f'background CRITICAL counts vs paper sweep_ext.csv: {nref} rows, mismatches: {e2}')
    ok = ok and e1 == 0 and e2 == 0 and nref > 0
    print('ALL CHECKS PASSED' if ok else 'CHECK FAILED')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
