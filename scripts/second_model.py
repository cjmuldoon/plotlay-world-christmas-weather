# The biggest gaps between the forecast and the average, checked: each GEFS run's high, and ECMWF's IFS (open data, CC BY 4.0)
# at the same cells and the four round them, the same local solar day.   python py/second_model.py <build dir> <city> ...
import sys, json, datetime, requests, numpy as np, eccodes as ec
B = sys.argv[1]; C = json.load(open(f'{B}/numbers.json'))['cities']; e = np.load(f'{B}/raw/fc/gefs.npz')['tmax'].astype('f4'); lsm = np.load(f'{B}/raw/era5/lsm.npy')
D = datetime.datetime; H = datetime.timedelta(hours=1); S = requests.Session(); base = 'https://data.ecmwf.int/forecasts'
r = D.now(datetime.timezone.utc).replace(tzinfo=None); r = r.replace(hour=r.hour // 12 * 12, minute=0, second=0, microsecond=0)
u = lambda r, s: f'{base}/{r:%Y%m%d}/{r:%H}z/ifs/0p25/oper/{r:%Y%m%d%H}0000-{s}h-oper-fc'
DAY = D(2026, 12, 25)
while S.head(u(r, int((DAY + 36 * H - r) / H)) + '.index').status_code != 200: r -= 12 * H
print('ECMWF IFS run', r)
def fld(s, p):
    for l in S.get(u(r, s) + '.index').text.splitlines():
        j = json.loads(l)
        if j['param'] == p:
            b = S.get(u(r, s) + '.grib2', headers={'Range': f"bytes={j['_offset']}-{j['_offset'] + j['_length'] - 1}"}).content; g = ec.codes_new_from_message(b); lo = ec.codes_get(g, 'longitudeOfFirstGridPointInDegrees'); v = ec.codes_get_values(g).reshape(721, 1440) - 273.15; ec.codes_release(g); return np.roll(v, int(round(lo * 4)) % 1440, axis=1)
    raise SystemExit(p)
steps = [s for s in range(0, 145, 3) if DAY - 11 * H <= r + s * H <= DAY + 36 * H]; MX = {s: fld(s, 'mx2t3') for s in steps}
OUT = {}
for k in sys.argv[2:]:
    la, lo = C[k]['at']; i, j = round((90 - la) * 4), round((lo % 360) * 4) % 1440; off = -np.floor(((lo + 180) % 360 - 180) / 15 + .5)
    i, j = min(((a, b % 1440) for a in range(i - 2, i + 3) for b in range(j - 2, j + 3) if lsm[a, b % 1440] >= .5), key=lambda q: (q[0] - i) ** 2 + ((q[1] - j) * np.cos(np.radians(la))) ** 2)
    day = [s for s in steps if 0 < (r + s * H - DAY) / H - off <= 24]; ec_ = max(MX[s][i, j] for s in day); near = [round(float(max(MX[s][i + a, j + b] for s in day)), 1) for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1))]
    OUT[k] = {'ecmwf': round(float(ec_), 1), 'gefs': C[k]['fc_high']}; g = np.sort(e[:, i, j]); print(f"{k}: average {C[k]['mean_high']}, hottest in ERA5 {C[k]['max_high']} ({C[k]['max_year']}) | GEFS runs min {g[0]:.1f} median {np.median(g):.1f} max {g[-1]:.1f} | ECMWF {ec_:.1f}, neighbours {near} | cell {90 - i / 4}, {((j / 4 + 180) % 360) - 180}, GEFS neighbours", [round(float(np.median(e[:, i + a, j + b])), 1) for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1))], 'lsm', round(float(lsm[i, j]), 2))
# Cape Town's cell is one of a coast from about 22 to 37 degrees: its forecast is shown only when the two models agree within 2
N = json.load(open(f'{B}/numbers.json')); N['second_model'] = {'run': r.isoformat() + 'Z', 'cities': OUT}; N['fc_left_out'] = [k for k in ('Cape Town',) if k in OUT and abs(OUT[k]['ecmwf'] - OUT[k]['gefs']) > 2]
json.dump(N, open(f'{B}/numbers.json', 'w'), indent=1, ensure_ascii=False); print('left out of the forecast:', N['fc_left_out'] or 'none')
