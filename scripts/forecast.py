# The forecast for 25 December 2026 as NOAA issued it: GEFS, the ensemble of NOAA's global model, 31 runs from slightly
# different starts, 0.25 degree, every 3 hours. On the same local solar day as the history (py/era5.py). No forecast of our own.
#   snow     depth on the ground at the step nearest local solar noon, cm: each run, and the median of the 31
#   high     the highest of the day's 3-hourly 2 m temperatures and the 3 or 6 hour maxima that end in the day: each run, and the median
#   cloud    the average cover over the hours to about 3 pm, the median
# Public domain (NOAA/NWS), read by byte range from the open data bucket on AWS.
#   python py/forecast.py <build dir> [YYYYMMDDHH]  -> raw/fc/gefs.npz, raw/fc/meta.json
import sys, os, json, datetime, threading, numpy as np, requests, eccodes as ec
from concurrent.futures import ThreadPoolExecutor
B = sys.argv[1]; D = datetime.datetime; H = datetime.timedelta(hours=1); DAY = D(2026, 12, 25); loc = threading.local()
E = 'https://noaa-gefs-pds.s3.amazonaws.com/'; MEM = ['gec00'] + [f'gep{i:02d}' for i in range(1, 31)]
url = lambda run, m, f: f'{E}gefs.{run:%Y%m%d}/{run:%H}/atmos/pgrb2sp25/{m}.t{run:%H}z.pgrb2s.0p25.f{f:03d}'
def get(u, rng=None):
    if not hasattr(loc, 's'): loc.s = requests.Session()
    for n in range(6):
        try:
            r = loc.s.get(u, headers={'Range': f'bytes={rng[0]}-{rng[1]}'} if rng else {}, timeout=60); r.raise_for_status(); return r.content
        except Exception as e: err = e
    raise err
lon = np.arange(1440) * .25; lon[lon >= 180] -= 360; off = -np.floor(lon / 15 + .5).astype(int)   # UTC = solar + off
last = DAY + 36 * H; step = lambda run, t: int(np.ceil((t - run) / H / 3) * 3)
def latest():
    n = D.now(datetime.timezone.utc).replace(tzinfo=None); r = n.replace(hour=n.hour // 6 * 6, minute=0, second=0, microsecond=0)
    for _ in range(8):
        f = step(r, last)
        with ThreadPoolExecutor(16) as ex: ok = all(ex.map(lambda m: requests.head(url(r, m, f) + '.idx', timeout=30).status_code == 200, MEM))
        if ok: return r
        r -= 6 * H
    raise SystemExit('no whole GEFS run found')
run = D.strptime(sys.argv[2], '%Y%m%d%H') if len(sys.argv) > 2 else latest(); print('GEFS run', run, flush=True)
# the final must carry a forecast issued on the day asked for (refresh.sh: 24 December, UTC); checked before anything is read or changed
need = os.environ.get('NEED_RUN')
if need and run < D.strptime(need, '%Y-%m-%d') and os.environ.get('ALLOW_OLD') != '1':
    raise SystemExit(f'STOPPED: the newest whole GEFS run is {run:%d %B %H}:00 UTC, older than {need}. Nothing was changed. Try again later, or set ALLOW_OLD=1 to go ahead with it.')
fs = [f for f in range(0, 400, 3) if DAY - 12 * H <= run + f * H <= last]; hs = [int((run + f * H - DAY) / H) for f in fs]
near = lambda s: np.array([hs[int(np.argmin([abs(h - (s + o)) for h in hs]))] for o in off])
N12, N15 = near(12), near(15)
def member(m):
    s = np.zeros((721, 1440), 'f4'); x = np.full_like(s, -999); c = np.zeros_like(s)
    for f, h in zip(fs, hs):
        so = h - off; idx = get(url(run, m, f) + '.idx').decode().strip().split('\n'); o = [int(l.split(':')[1]) for l in idx]
        want = [('t', ':TMP:2 m above ground:')]
        if (N12 == h).any(): want.append(('s', ':SNOD:surface:'))
        if (N15 == h).any(): want.append(('c', ':TCDC:entire atmosphere:'))
        want.append(('x', ':TMAX:2 m above ground:'))
        for k, key in want:
            i = next(i for i, l in enumerate(idx) if key in l); g = ec.codes_new_from_message(get(url(run, m, f), (o[i], o[i + 1] - 1 if i + 1 < len(o) else '')))
            ec.codes_set(g, 'missingValue', 9.999e20); v = ec.codes_get_values(g).reshape(721, 1440).astype('f4'); v[v > 1e20] = np.nan; ec.codes_release(g)
            if k == 's': q = N12 == h; s[:, q] = np.nan_to_num(v[:, q]) * 100
            elif k == 'c': q = N15 == h; c[:, q] = v[:, q]
            else:
                w = 0 if k == 't' else int(idx[i].split(':')[5].split('-')[1].split()[0]) - int(idx[i].split(':')[5].split('-')[0]); q = (so - w >= 0) & (so < 24 if k == 't' else so <= 24); x[:, q] = np.maximum(x[:, q], v[:, q] - 273.15)
    print(m, end=' ', flush=True); return s, x, c
with ThreadPoolExecutor(10) as ex: M = list(ex.map(member, MEM))
S, X, C = (np.array([m[i] for m in M]) for i in range(3)); assert S.shape[0] == 31 and X.min() > -100
np.savez_compressed(f'{B}/raw/fc/gefs.npz', snow=S.astype('f2'), tmax=X.astype('f2'), snow_med=np.median(S, 0), tmax_med=np.median(X, 0), cloud_med=np.median(C, 0))
json.dump({'model': 'NOAA GEFS', 'run': run.isoformat() + 'Z', 'members': 31, 'steps': fs, 'fetched_utc': D.now(datetime.timezone.utc).isoformat()[:16] + 'Z'}, open(f'{B}/raw/fc/meta.json', 'w')); print('ok')
