# The check on ERA5: snow depth measured at weather stations on 25 December (GHCN-Daily, NOAA NCEI, public domain) against
# the ERA5 cell they stand in, same years: 2.5 cm (1 inch) or more at the station, 4.5 cm or more in ERA5 (py/threshold.py). A station's day with no snow depth value is left out, never read
# as no snow. -> tables/station_check.csv, numbers for the page
import sys, os, csv, io, glob, json, numpy as np, requests
B = sys.argv[1]
ST = [('New York', 'USW00094728', 'Central Park'), ('Minneapolis', 'USW00014922', 'airport'), ('Toronto', 'CAN06158733', 'Pearson airport'), ('Montreal', 'CAN07025250', 'Trudeau airport'),
      ('Oslo', 'NOM00001492', 'Blindern'), ('Stockholm', 'SWM00002485', 'Observatory'), ('Berlin', 'GM000003342', 'Potsdam'), ('Munich', 'GMM00010863', 'Weihenstephan')]
loc = {l[:11]: (float(l[12:20]), float(l[21:30])) for l in open(f'{B}/raw/ghcn/stations.txt')}
E = {int(os.path.basename(f)[:4]): np.load(f)['snow'] for f in sorted(glob.glob(f'{B}/raw/era5/[12]*.npz')) if 'tmp' not in f}
rows = []
for city, sid, nm in ST:
    p = f'{B}/raw/ghcn/{sid}.csv'
    if not os.path.exists(p): open(p, 'wb').write(requests.get(f'https://noaa-ghcn-pds.s3.amazonaws.com/csv/by_station/{sid}.csv', timeout=120).content)
    s = {}
    for r in csv.reader(open(p)):
        if r[2] == 'SNWD' and r[1][4:] == '1225' and not r[5]: s[int(r[1][:4])] = int(r[3]) / 10
    la, lo = loc[sid]; i, j = round((90 - la) * 4), round((lo % 360) * 4) % 1440
    ys = [y for y in s if y in E]; a = np.array([s[y] >= 2.5 for y in ys]); b = np.array([E[y][i, j] >= 45 for y in ys]); allb = np.mean([E[y][i, j] >= 45 for y in E])
    if not len(ys): print(city, 'none'); continue
    rows.append({'city': city, 'station': nm, 'id': sid, 'years': len(ys), 'first': min(ys), 'last': max(ys), 'station_white': int(a.sum()), 'era5_white': int(b.sum()), 'agree': int((a == b).sum()), 'station_pct': round(100 * a.mean()), 'era5_pct': round(100 * b.mean())})
with open(f'{B}/tables/station_check.csv', 'w', newline='') as f: w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
print([(r['city'], r['station_pct'], r['era5_pct'], r['agree'], r['years']) for r in rows])
