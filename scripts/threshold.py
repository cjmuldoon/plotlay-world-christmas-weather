# Which ERA5 depth agrees best with a measured 2.5 cm? Every GHCN-Daily station with a 25 December snow depth in 40+ years.
import csv, glob, os, sys, numpy as np, requests, gzip, io
from concurrent.futures import ThreadPoolExecutor
B = sys.argv[1]
E = {int(os.path.basename(f)[:4]): np.load(f)['snow'] for f in sorted(glob.glob(f'{B}/raw/era5/[12]*.npz')) if 'tmp' not in f}
loc = {l[:11]: (float(l[12:20]), float(l[21:30]), float(l[31:37])) for l in open(f'{B}/raw/ghcn/stations.txt')}
os.makedirs(f'{B}/raw/ghcn/xmas', exist_ok=True)
def yr(y):   # by_year holds every station; keep the 25 December snow depths only
    p = f'{B}/raw/ghcn/xmas/{y}.csv'
    if not os.path.exists(p):
        r = requests.get(f'https://noaa-ghcn-pds.s3.amazonaws.com/csv.gz/by_year/{y}.csv.gz', timeout=600, stream=True); r.raise_for_status()
        out = []
        for l in io.TextIOWrapper(gzip.GzipFile(fileobj=r.raw), 'ascii'):
            if l[12:20] == f'{y}1225' and l[21:25] == 'SNWD': q = l.split(','); out.append(f'{q[0]},{q[3]},{q[5]}\n')
        open(p + '.tmp', 'w').writelines(out); os.replace(p + '.tmp', p)
    return y, [l.strip().split(',') for l in open(p)]
ys = [int(y) for y in sys.argv[2].split(',')] if len(sys.argv) > 2 else sorted(E)
S, M, R = [], [], []
with ThreadPoolExecutor(6) as ex:
    for y, rows in ex.map(yr, ys):
        for i, v, q in rows:
            if q or i not in loc or loc[i][2] > 1200: continue
            la, lo, _ = loc[i]; e = E[y][round((90 - la) * 4), round((lo % 360) * 4) % 1440] / 10
            S.append(int(v) / 10); M.append(e); R.append('NA' if i[:2] in ('US', 'CA') else 'EU' if lo > -30 and lo < 60 else 'other')
S, M, R = map(np.array, (S, M, R)); print(len(S), 'station days', len(ys), 'years')
for th in (2.5, 4, 5, 6, 7, 8, 10, 12, 15):
    print(th, ' '.join(f"{g}: st {100 * (S[m] >= 2.5).mean():.0f}% era {100 * (M[m] >= th).mean():.0f}% agree {100 * ((S[m] >= 2.5) == (M[m] >= th)).mean():.0f}% |" for g, m in [('all', R != ''), ('NA', R == 'NA'), ('EU', R == 'EU'), ('other', R == 'other')]))
np.savez_compressed(f'{B}/work/pairs.npz', S=S, M=M, R=R)
import json
st = 100 * (S >= 2.5).mean(); T = {th: 100 * (M >= th).mean() for th in np.arange(2.5, 8.1, .5)}; best = min(T, key=lambda t: abs(T[t] - st))
json.dump({'years': len(ys), 'n': len(S), 'station_pct': round(st), 'best_cm': float(best), 'era5_pct': round(T[best]), 'agree_pct': round(100 * ((S >= 2.5) == (M >= best)).mean()), 'by_cm': {str(k): round(v, 1) for k, v in T.items()}}, open(f'{B}/tables/threshold.json', 'w'), indent=1)
