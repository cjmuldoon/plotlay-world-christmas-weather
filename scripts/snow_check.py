# A city is called white this Christmas only when NOAA (most of the 31 GEFS runs) and at least one independent model (ECMWF IFS first,
# then DWD ICON and Canada's GEM, read through Open-Meteo) have 2.5 cm or more at the city at local midday. MET Norway (built on
# ECMWF) and GFS (NOAA's own) are not counted as independent.   python py/snow_check.py <build dir>
import sys, json, requests
B = sys.argv[1]; N = json.load(open(f'{B}/numbers.json')); C = N['cities']; M = {'ECMWF': 'ecmwf_ifs025', 'ICON': 'icon_seamless', 'GEM': 'gem_seamless'}; OUT = {}
for k, v in C.items():
    if v['fc_runs_white'] < 1: v['fc_white'] = False; continue
    la, lo = v['at']; h = 12 - round(lo / 15); assert 0 <= h < 24, k
    r = requests.get('https://api.open-meteo.com/v1/forecast', params=dict(latitude=la, longitude=lo, hourly='snow_depth', models=','.join(M.values()), start_date='2026-12-25', end_date='2026-12-25', timezone='UTC'), timeout=60); r.raise_for_status(); d = r.json()['hourly']; i = d['time'].index(f'2026-12-25T{h:02d}:00')
    o = {n: d[f'snow_depth_{m}'][i] for n, m in M.items()}; assert o['ECMWF'] is not None, k; o = {n: round(x * 100, 1) for n, x in o.items() if x is not None}
    OUT[k] = o; v['fc_white'] = v['fc_runs_white'] >= 16 and any(x >= 2.5 for x in o.values()); print(k, v['fc_runs_white'], 'of 31, GEFS', v['fc_snow_cm'], 'cm', o, 'WHITE' if v['fc_white'] else 'not called white')
N['second_snow'] = OUT; json.dump(N, open(f'{B}/numbers.json', 'w'), indent=1, ensure_ascii=False)
