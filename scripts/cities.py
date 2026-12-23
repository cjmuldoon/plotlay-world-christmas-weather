# The named cities' figures: history (station record where one is kept, else the ERA5 cell) and this year's forecast, the
# day's records, and what the page and the video say. -> numbers.json, tables/*.csv
import sys, os, csv, glob, json, numpy as np
B = sys.argv[1]
C = {'New York': (40.78, -73.97, 'USW00094728'), 'Toronto': (43.68, -79.63, 'CAN06158733 CAN06158731'), 'Montreal': (45.47, -73.75, 'CAN07025250 CAN0702S006'), 'Minneapolis': (44.88, -93.23, 'USW00014922'), 'Chicago': (41.96, -87.93, 'USW00094846'), 'Denver': (39.76, -104.87, 'USW00023062'), 'Vancouver': (49.2, -123.18, 'CAN01108447 CAN01108395'),
     'London': (51.5, -.1, ''), 'Paris': (48.85, 2.35, ''), 'Berlin': (52.38, 13.06, 'GM000003342'), 'Munich': (48.4, 11.7, 'GMM00010863'), 'Oslo': (59.94, 10.72, 'NOM00001492'), 'Stockholm': (59.35, 18.05, 'SWM00002485'), 'Helsinki': (60.3, 24.96, ''), 'Rovaniemi': (66.56, 25.83, ''), 'Reykjavik': (64.13, -21.9, ''), 'Moscow': (55.83, 37.62, ''),
     'Bethlehem': (31.7, 35.2, ''), 'Beijing': (39.9, 116.4, ''), 'Sapporo': (43.06, 141.33, ''), 'Sydney': (-33.95, 151.0, ''), 'Adelaide': (-34.92, 138.75, ''), 'Perth': (-31.95, 116.0, ''), 'Cape Town': (-33.9, 18.75, ''), 'Rio de Janeiro': (-22.85, -43.4, ''), 'Buenos Aires': (-34.6, -58.6, ''), 'Nairobi': (-1.3, 36.8, '')}
E = {int(os.path.basename(f)[:4]): np.load(f) for f in sorted(glob.glob(f'{B}/raw/era5/[12]*.npz')) if 'tmp' not in f}
e = np.load(f'{B}/raw/fc/gefs.npz'); esn = e['snow'].astype('f4'); etx = e['tmax'].astype('f4'); lsm = np.load(f'{B}/raw/era5/lsm.npy'); ys = sorted(E); SNOW = 4.5   # cm in ERA5, as py/grids.py
SN = np.stack([E[y]['snow'] for y in ys]) / 10; TX = np.stack([E[y]['tmax'] for y in ys]) / 100; TN = np.stack([E[y]['tmin'] for y in ys]) / 100
def cell(la, lo):   # the nearest land cell (a shore city's own cell is often sea)
    i, j = round((90 - la) * 4), round((lo % 360) * 4) % 1440
    return min(((a, b % 1440) for a in range(i - 2, i + 3) for b in range(j - 2, j + 3) if lsm[a, b % 1440] >= .5), key=lambda q: (q[0] - i) ** 2 + (((q[1] - j + 720) % 1440 - 720) * np.cos(np.radians(la))) ** 2)
def station(ids):
    s = {}
    for sid in ids.split():
        p = f'{B}/raw/ghcn/{sid}.csv'
        if not os.path.exists(p):
            import requests; r = requests.get(f'https://noaa-ghcn-pds.s3.amazonaws.com/csv/by_station/{sid}.csv', timeout=120)
            if r.status_code != 200: print('no', sid); continue
            open(p, 'wb').write(r.content)
        for r in csv.reader(open(p)):
            if len(r) > 5 and r[2] == 'SNWD' and r[1][4:] == '1225' and not r[5] and 1940 <= int(r[1][:4]) <= 2025: s.setdefault(int(r[1][:4]), int(r[3]) / 10)
    return s
sky = lambda c: 'clear' if c < 25 else 'some cloud' if c < 60 else 'cloudy'
deg = lambda v: f'{int(np.floor(float(v) + .5))}°C'.replace('-', '−')
out = {}
for k, (la, lo, ids) in C.items():
    i, j = cell(la, lo); st = station(ids) if ids else {}; use = len(st) >= 50
    w, n = (sum(v >= 2.5 for v in st.values()), len(st)) if use else (int((SN[:, i, j] >= SNOW).sum()), len(ys)); pc = 100 * w / n; ew = int((SN[:, i, j] >= SNOW).sum())
    last = max((y for y in (st if use else ys) if (st[y] >= 2.5 if use else SN[ys.index(y), i, j] >= SNOW)), default=None)
    sc = float(e['snow_med'][i, j]); t = float(e['tmax_med'][i, j]); runs = int((esn[:, i, j] >= 2.5).sum()); cl = float(e['cloud_med'][i, j])
    out[k] = {'at': [la, lo], 'white': w, 'of': n, 'pct': round(pc), 'source': 'station' if use else 'ERA5', 'era5_white': ew, 'era5_of': len(ys), 'last_white': last, 'white_text': f'{round(pc)}%', 'mean_high': round(float(TX[:, i, j].mean()), 1), 'max_high': round(float(TX[:, i, j].max()), 1), 'max_year': ys[int(TX[:, i, j].argmax())],
              'fc_high': round(t, 1), 'fc_snow_cm': round(sc, 1), 'fc_runs_white': runs, 'fc_low': round(float(np.percentile(etx[:, i, j], 10)), 1), 'fc_top': round(float(np.percentile(etx[:, i, j], 90)), 1), 'fc_cloud': round(cl), 'fc_sky': sky(cl), 'fc_text': deg(t), 'fc_white': runs >= 16}
    print(k, {a: b for a, b in out[k].items() if a not in ('at',)})
with open(f'{B}/tables/city_years.csv', 'w', newline='') as f:   # every Christmas in every city, for the notebook to recount
    w = csv.writer(f); w.writerow(['city', 'year', 'era5_snow_cm', 'era5_high_c', 'era5_low_c', 'station_snow_cm'])
    for k, (la, lo, ids) in C.items():
        i, j = cell(la, lo); st = station(ids) if ids else {}
        for n, y in enumerate(ys): w.writerow([k, y, round(float(SN[n, i, j]), 1), round(float(TX[n, i, j]), 1), round(float(TN[n, i, j]), 1), st.get(y, '')])
land = lsm >= .5; lab = lambda i, j: [90 - i / 4, ((j / 4 + 180) % 360) - 180]
def ext(A, f):
    M = np.where(land[None], A, np.nan); k = np.unravel_index(getattr(np, f)(M), M.shape); return {'year': ys[k[0]], 'value': round(float(A[k]), 1), 'at': lab(*k[1:])}
area = np.cos(np.radians(90 - np.arange(721) / 4))[:, None] * np.ones(1440); area[0] = area[-1] = 0; ln = land & (np.arange(721)[:, None] < 360)
share = [round(100 * float((area * ((SN[k] >= SNOW) & ln)).sum() / (area * ln).sum()), 1) for k in range(len(ys))]
gt = np.where(land, e['tmax_med'], np.nan); a = np.unravel_index(np.nanargmax(gt), gt.shape)
numbers = {'years': [ys[0], ys[-1], len(ys)], 'cities': out, 'hottest': ext(TX, 'nanargmax'), 'coldest': ext(TN, 'nanargmin'), 'nh_land_white_pct_by_year': dict(zip(map(str, ys), share)), 'fc_hottest': {'value': round(float(gt[a]), 1), 'at': lab(*a)}, 'forecast': json.load(open(f'{B}/raw/fc/meta.json'))}
fnh = e['snow_med'] >= 2.5; numbers['fc_nh_land_white_pct'] = round(100 * float((area * (fnh & ln)).sum() / (area * ln).sum()), 1)
json.dump(numbers, open(f'{B}/numbers.json', 'w'), indent=1, ensure_ascii=False)
with open(f'{B}/tables/cities.csv', 'w', newline='') as f:
    w = csv.writer(f); ks = [k for k in out['London'] if k not in ('at', 'white_text', 'fc_text')]; w.writerow(['city', 'lat', 'lng', *ks]); [w.writerow([c, *v['at'], *(v[k] for k in ks)]) for c, v in out.items()]
print({k: numbers[k] for k in ('years', 'hottest', 'coldest', 'fc_hottest', 'fc_nh_land_white_pct')}, share[:5], share[-5:])
