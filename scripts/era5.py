# Every Christmas Day since 1940 from ERA5 (Copernicus Climate Change Service / ECMWF), read anonymously from Google's
# ARCO-ERA5 copy, one 0.25 degree global field per variable and hour. One rule for the day, everywhere: LOCAL SOLAR time.
# A column of cells at longitude L is at solar hour h when UTC = h - L / 15, so its 25 December is its own 24 hours.
#   snow: depth at local solar noon on 25 December, in cm of actual snow (water equivalent / snow density)
#   temperature: highest and lowest of the 24 hourly 2 m values of the local solar day
#   python py/era5.py <build dir> [first] [last]   -> raw/era5/<year>.npz (snow cm x10, tmax, tmin C x100, int16)
import sys, os, datetime, numpy as np, requests, threading
from concurrent.futures import ThreadPoolExecutor
from numcodecs import Blosc
B = sys.argv[1]; Y0 = int(sys.argv[2]) if len(sys.argv) > 2 else 1940; Y1 = int(sys.argv[3]) if len(sys.argv) > 3 else 2025
Z = 'https://storage.googleapis.com/gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3'
E = datetime.datetime(1900, 1, 1); codec = Blosc(); loc = threading.local()
def field(v, t):
    if not hasattr(loc, 's'): loc.s = requests.Session()
    k = int((t - E).total_seconds() // 3600)
    for n in range(6):
        try:
            r = loc.s.get(f'{Z}/{v}/{k}.0.0', timeout=60); r.raise_for_status()
            return np.frombuffer(codec.decode(r.content), '<f4').reshape(721, 1440)
        except Exception as e: err = e
    raise err
lon = np.arange(1440) * .25; lon[lon >= 180] -= 360
off = -np.floor(lon / 15 + .5).astype(int)          # UTC = solar + off, nearest whole hour
for y in range(Y0, Y1 + 1):
    out = f'{B}/raw/era5/{y}.npz'
    if os.path.exists(out): continue
    d0 = datetime.datetime(y, 12, 25)
    snow = np.zeros((721, 1440), 'f4'); mx = np.full((721, 1440), -999., 'f4'); mn = np.full((721, 1440), 999., 'f4')
    def snowcol(o):
        t = d0 + datetime.timedelta(hours=12 + int(o)); c = off == o
        a, d = field('snow_depth', t), field('snow_density', t)
        snow[:, c] = (a[:, c] * 1000 / np.maximum(d[:, c], 50)) * 100
    lock = threading.Lock()
    def temp(h):                                    # h = UTC hours from 25 Dec 00Z
        c = (h - off >= 0) & (h - off < 24); a = field('2m_temperature', d0 + datetime.timedelta(hours=h)) - 273.15
        assert np.isfinite(a).all()
        with lock: mx[:, c] = np.maximum(mx[:, c], a[:, c]); mn[:, c] = np.minimum(mn[:, c], a[:, c])
    with ThreadPoolExecutor(24) as ex:
        list(ex.map(snowcol, np.unique(off))); list(ex.map(temp, range(int(off.min()), int(off.max()) + 24)))
    snow = np.nan_to_num(snow)
    np.savez_compressed(out + '.tmp.npz', snow=np.clip(snow * 10, 0, 32000).round().astype('i2'), tmax=(mx * 100).round().astype('i2'), tmin=(mn * 100).round().astype('i2'))
    os.replace(out + '.tmp.npz', out); print(y, datetime.datetime.now().strftime('%H:%M:%S'), flush=True)
