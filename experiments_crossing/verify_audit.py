"""Second computation of the audit_sweeps.c results, in Python.

1. The unmodified setting must equal the main results (sweep_ext.csv,
   scheduler_sweep.csv, episodes.csv).
2. Sensor generator, fusion, zones, detection of the waiting person, late
   appearance, coalescing and the queue simulations are written again here and
   compared with the CSV files row by row.
Exit code 0 only when everything matches.
"""
import csv, heapq, os, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from verify_crossing import M, mix, hr, tri, episode, controller

R = 'results/'
SVC, DL = (3, 6, 9, 9), (300, 100, 40, 40)
GAPS, LOADS = (0, 12, 24, 60), (100, 200, 300, 400)
POLS = ('FIFO', 'SAFETY-AWARE', 'ZONE-FIFO', 'EDF', 'P-ZONE-FIFO', 'DROP-EXPIRED')


def cdiv(a, b):                       # C integer division
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b > 0) else -q


def fuse(us, pr, mo):
    ue, pe = us != 0 and us <= 350, pr < 150
    s1 = min(100, 50 + (350 - us) * 50 // 345) if ue else 0
    s2 = min(100, 60 + (150 - pr) * 40 // 147) if pe else 0
    s3 = (mo - 20) * 100 // 80 if mo > 20 else 0
    c = (35 * s1 + 25 * s2 + 40 * s3) // 100
    if ue and us < 100 and not pe: c -= 20
    if pe and us != 0 and not ue: c -= 10
    c = max(0, min(100, c))
    d = (us * 40 + pr * 60) // 100 if ue and pe else pr if pe else us if ue else 400
    return c, d, c >= 40 and (s3 >= 20 or (ue and pe and d <= 200))


def stream(seed):
    """(time, zone, risk) of the 1,000 generated frames."""
    x = seed
    def rnd():
        nonlocal x
        x ^= (x << 13) & M; x ^= x >> 17; x ^= (x << 5) & M
        return x
    def r(lo, hi): return lo if hi <= lo else lo + rnd() % (hi - lo + 1)
    def noise(a): return cdiv(r(0, 2 * a) + r(0, 2 * a), 2) - a
    def cl(v, lo, hi): return max(lo, min(hi, v))
    for _ in range(8): rnd()
    left = t = 0
    out = []
    for _ in range(1000):
        if left <= 0:
            q, mv, step = r(0, 99), 0, 0
            if q < 25: sc, left, td, door, v = 'I', r(2, 5), 400, 0, r(0, 35)
            elif q < 50:
                sc, left, td, step = 'A', r(6, 10), r(300, 380), r(25, 50)
                door = r(0, 99) < 60
                v = r(0, 2) if door else r(0, 8)
            elif q < 62: sc, left, td, door, v = 'C', r(5, 8), r(160, 260), 0, r(4, 15)
            elif q < 74: sc, left, td, door, v = 'S', r(4, 8), r(50, 250), r(0, 99) < 40, r(0, 3)
            elif q < 88:
                sc, left, td = 'O', r(3, 6), r(60, 320)
                mv, door, v = r(0, 99) < 35, 0, r(0, 20)
            else: sc, left, td, door, v = 'N', r(2, 4), 400, 0, r(0, 25)
        dist = 400
        if sc == 'I': mo = r(0, 12)
        elif sc == 'A':
            td -= step + noise(8)
            if td < 25: td = r(25, 35)
            dist = td
            mo = cl(40 + cdiv(400 - dist, 8) + r(0, 15), 0, 100)
        elif sc == 'C':
            td = cl(td + r(0, 60) - 30, 50, 260)
            dist, mo = td, r(55, 100)
        elif sc == 'S': dist, mo = td, r(0, 15)
        elif sc == 'O': dist, mo = td + noise(2), r(30, 55) if mv else r(0, 10)
        else:
            mo = r(50, 85)
            if r(0, 99) < 35: dist = r(30, 70)
        pd = 400 if sc == 'N' else dist
        us = 400 if dist >= 400 else cl(dist + noise(6), 5, 400)
        if r(0, 99) < 3: us = 0
        pr = cl(pd + noise(4), 3, 150) if pd <= 150 else 150
        t += r(4, 9) if sc in 'ACS' else r(6, 14)
        left -= 1
        c, d, present = fuse(us, pr, mo)
        if not present: out.append((t, 0, min(34, c // 4))); continue
        risk = max(0, (400 - d) * 60 // 400) + c // 5 + 10 * bool(door) + min(20, v) // 2
        w = v * 1000 // 36
        crit = max(150, 100 + w * 4 // 10 + w * w // 1000) if door or v else 100
        z = 2 if d <= crit else 1 if d <= 300 else 0
        lo, hi = ((0, 34), (35, 69), (70, 100))[z]
        out.append((t, z, cl(risk, lo, hi)))
    return out


def coalesce(ev):
    out, start = [], {}
    for t, z, k in ev:
        if z and z in start and t - start[z] <= 25: continue
        if z: start[z] = t
        out.append((t, z, k))
    return out


def serve(ev, pol):
    """ev: sorted (arrival, zone, risk). Returns finish time, None = dropped."""
    n, fin, t, i, q = len(ev), {}, 0, 0, []
    left = [SVC[z] for _, z, _ in ev]
    def key(j):
        a, z, _ = ev[j]
        return (a, j) if pol == 'FIFO' else (a + DL[z], j) if pol == 'EDF' else (-z, a, j)
    while len(fin) < n:
        while i < n and ev[i][0] <= t:
            if pol == 'SAFETY-AWARE': q.append(i)
            else: heapq.heappush(q, (key(i), i))
            i += 1
        if pol == 'DROP-EXPIRED':
            while q and t + SVC[ev[q[0][1]][1]] > ev[q[0][1]][0] + DL[ev[q[0][1]][1]]:
                fin[heapq.heappop(q)[1]] = None
        if not q:
            if i < n: t = ev[i][0]
            continue
        if pol == 'SAFETY-AWARE':
            j = min(q, key=lambda j: (-max(ev[j][1], int(t - ev[j][0] >= 250)), -ev[j][2], ev[j][0], j))
            q.remove(j)
        elif pol == 'P-ZONE-FIFO':
            j = q[0][1]
            step = min(left[j], ev[i][0] - t) if i < n else left[j]
            t += step; left[j] -= step
            if left[j] == 0: heapq.heappop(q); fin[j] = t
            continue
        else: j = heapq.heappop(q)[1]
        t += SVC[ev[j][1]]
        fin[j] = t
    return [fin[j] for j in range(n)]


def exposed(ep, go):
    if go < 0 or not ep['veh']: return False
    arr = ep['d0'] * 1000 // ep['v']
    return go <= arr <= go + 600000 // ep['child']


def conflict(ep, go, rx):
    if not exposed(ep, go): return False
    return rx is None or ep['d0'] - ep['v'] * rx // 1000 < ep['v'] + ep['v'] ** 2 // 1000


def queue_seed(a):
    seed, go_ab = a
    frames, gap_rows, stop_rows = stream(seed), {}, {}
    for g in GAPS:
        now = prev = 0
        base = []
        for t, z, k in frames:
            now += max(g, t - prev); prev = t
            base.append((now, z, k))
        for name, ev in (('LONG_RAW', base), ('LONG_REFRAC25', coalesce(base))):
            for ld in LOADS:
                st = [(t * 100 // ld, z, k) for t, z, k in ev]
                hz = st[-1][0]
                for p in POLS:
                    if p == 'SAFETY-AWARE' and seed % 10: continue        # slow in Python
                    f = serve(st, p)
                    cr = [(e, x) for e, x in zip(st, f) if e[1] == 2]
                    gap_rows[name, g, seed, ld, p] = (len(cr), sum(x is None or x - e[0] > 40 for e, x in cr))
                for top in (0, 1):
                    al = []
                    for e, (go, ab) in enumerate(go_ab):
                        if ab < 0: continue
                        sd = mix(seed * 1000 + e)
                        al.append((hu4(sd) % 1000000 * hz // 1000000, 2 + top, 100, 1, e))
                    mx = sorted([(t, z, k, 0, j) for j, (t, z, k) in enumerate(st)] + al,
                                key=lambda r: (r[0], r[3], r[4]))
                    for p in POLS:
                        if top and p not in ('ZONE-FIFO', 'DROP-EXPIRED'): continue
                        if p == 'SAFETY-AWARE' and seed % 10: continue
                        f = serve([r[:3] for r in mx], p)
                        na = ms = dr = cf = 0
                        for r, x in zip(mx, f):
                            if not r[3]: continue
                            go, ab = go_ab[r[4]]
                            na += 1; dr += x is None
                            ms += x is None or x - r[0] > 40
                            cf += conflict(episode(seed, r[4]), go, None if x is None else ab + x - r[0] + 100)
                        stop_rows[name, g, seed, ld, p, top] = (na, ms, dr, cf)
    return gap_rows, stop_rows


def hu4(sd):
    from verify_crossing import hu
    return hu(sd, 0, 4)


def detect(sd, dmax, gmin):
    dist, t, k, run, third = hr(sd, 0, 901, 50, dmax), 0, 0, 0, 0
    while t < 3000:
        k += 1
        t += max(gmin, hr(sd, k, 902, 4, 9))
        if k == 3: third = t
        us = max(5, min(400, dist + tri(sd, k, 903, 6)))
        if hr(sd, k, 905, 0, 99) < 3: us = 0
        pr = 150 if dist > 150 else max(3, min(150, dist + tri(sd, k, 906, 4)))
        run = run + 1 if fuse(us, pr, hr(sd, k, 908, 0, 15))[2] else 0
        if run == 3: return t, third
    return None, third


def range_seed(seed):
    out = defaultdict(int)
    for e in range(24):
        ep, sd = episode(seed, e), mix(seed * 1000 + e)
        for dm in (150, 250):
            for g in (0, 24, 60):
                t, third = detect(sd, dm, g)
                key = (dm, g)
                if t is None:
                    c = conflict(ep, third, None)
                    for d in ('NO-ASSIST', 'CHECK-ONCE', 'FULL'):
                        out[key + (d, 'conflict')] += c; out[key + (d, 'conflict_undetected')] += c
                    continue
                for d in ('NO-ASSIST', 'CHECK-ONCE', 'FULL'): out[key + (d, 'detected')] += 1
                g1, _ = controller(ep, t, False)
                go, ab = controller(ep, t, True)
                out[key + ('NO-ASSIST', 'conflict')] += conflict(ep, t, None)
                out[key + ('CHECK-ONCE', 'conflict')] += conflict(ep, g1, None)
                out[key + ('FULL', 'conflict')] += conflict(ep, go, None if ab < 0 else ab + 109)
                out[key + ('FULL', 'aborts')] += ab >= 0
                out[key + ('FULL', 'needless')] += ab >= 0 and not exposed(ep, go)
        # late appearance: 1-10 s, watched for 8 s
        if ep['veh'] == 2:
            ep['em'] = hr(sd, 0, 6, 1000, 10000)
            ep['d0'] = hr(sd, 0, 7, 2000, 7000) + ep['v'] * ep['em'] // 1000
        t, _ = detect(sd, 150, 0)
        g1, _ = controller(ep, t, False)
        go, ab = controller(ep, t, True)
        out['late', 'noassist'] += conflict(ep, t, None)
        out['late', 'once'] += conflict(ep, g1, None)
        out['late', 'full'] += conflict(ep, go, None if ab < 0 else ab + 109)
        out['late', 'aborts'] += ab >= 0
        out['late', 'needless'] += ab >= 0 and not exposed(ep, go)
    return seed, dict(out)


def main():
    load = lambda f: list(csv.DictReader(open(R + f)))
    bad = 0
    def rep(name, n, k):
        nonlocal bad
        bad += k + (n == 0)
        print(f'{name}: {n} compared, {k} differ')

    gap = {(r['stream'], int(r['gap_min_ms']), int(r['seed']), int(r['load']), r['policy']):
           (int(r['crit_n']), int(r['crit_miss'])) for r in load('audit_gap.csv')}
    stq = {(r['stream'], int(r['gap_min_ms']), int(r['seed']), int(r['load']), r['policy'], int(r['stop_class'])):
           tuple(int(r[c]) for c in ('alerts', 'miss', 'drop', 'conflict')) for r in load('audit_stopq.csv')}
    eps = defaultdict(list)
    for r in load('episodes.csv'): eps[int(r['seed'])].append((int(r['go_full']), int(r['abort_full'])))

    # unmodified setting against the main result files
    n = k = 0
    for r in csv.DictReader(open('../experiments_extra/results/sweep_ext.csv')):
        q = (r['mode'], 0, int(r['seed']), int(r['load']), r['policy'])
        if q in gap: n += 1; k += gap[q] != (int(r['crit_n']), int(r['crit_miss']))
    rep('gap 0 vs sweep_ext.csv', n, k)
    n = k = 0
    for r in load('scheduler_sweep.csv'):
        q = (r['stream'], 0, int(r['seed']), int(r['load']), r['policy'], 0)
        if q in stq: n += 1; k += stq[q] != tuple(int(r[c]) for c in ('alerts', 'miss', 'drop', 'conflict'))
    rep('gap 0 vs scheduler_sweep.csv', n, k)
    main_c = defaultdict(lambda: [0] * 4)
    for r in load('episodes.csv'):
        a = main_c[int(r['seed'])]
        for i, c in enumerate(('exp_noassist', 'exp_once', 'cft_full', 'exp_full')): a[i] += int(r[c])
    er = load('audit_equipped.csv')
    rep('equipped vs episodes.csv', len(er), sum([int(r[c]) for c in
        ('noassist', 'once', 'full_all_stop', 'full_none_stop')] != main_c[int(r['seed'])] for r in er))

    seeds = range(1, 201)
    with ProcessPoolExecutor(min(8, os.cpu_count() or 4)) as ex:
        qr = list(ex.map(queue_seed, [(s, eps[s]) for s in seeds], chunksize=4))
        rr = list(ex.map(range_seed, seeds, chunksize=4))
    for name, i, ref in (('background misses', 0, gap), ('STOP alerts in the queue', 1, stq)):
        mine = {q: v for p in qr for q, v in p[i].items()}
        rep(name, len(mine), sum(ref.get(q) != v for q, v in mine.items()))
    tot = {'design': defaultdict(int), 'heldout': defaultdict(int)}
    for s, o in rr:
        for q, v in o.items(): tot['design' if s <= 100 else 'heldout'][q] += v
    n = k = 0
    for r in load('audit_range.csv'):
        for c in ('detected', 'conflict', 'conflict_undetected', 'aborts', 'needless'):
            n += 1; k += tot[r['split']][int(r['dmax_cm']), int(r['gap_min_ms']), r['design'], c] != int(r[c])
    rep('person at 50-150 / 50-250 cm', n, k)
    n = k = 0
    for r in load('audit_window.csv'):
        if (r['last_appear_s'], r['watch_s']) == ('10', '8'):
            for c in ('noassist', 'once', 'full', 'aborts', 'needless'):
                n += 1; k += tot[r['split']]['late', c] != int(r[c])
    rep('late appearance', n, k)
    print('ALL CHECKS PASSED' if not bad else 'CHECK FAILED')
    sys.exit(bool(bad))


if __name__ == '__main__':
    main()
