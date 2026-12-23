# The world's grids the pictures are drawn from: py/era5.py's years and py/forecast.py's fields made into plain float32
# files (row by row from the north, 0.25 degree, longitudes -180 to 180).
#   python py/grids.py <build dir>   -> work/g/*.bin, work/g/meta.json
import sys, os, glob, json, datetime, numpy as np, requests
from numcodecs import Blosc
from scipy import ndimage as nd
B = sys.argv[1]; O = f'{B}/work/g'
def save(n, a): a.astype('<f4').tofile(f'{O}/{n}.bin')
roll = lambda a: np.roll(a, 720, axis=-1)          # 0..359.75 -> -180..179.75
# land in ERA5's own mask: values are read over its land cells only and carried to the shore from the nearest one
lsm_p = f'{B}/raw/era5/lsm.npy'
if not os.path.exists(lsm_p):
    k = int((datetime.datetime(2020, 12, 25, 12) - datetime.datetime(1900, 1, 1)).total_seconds() // 3600)
    r = requests.get(f'https://storage.googleapis.com/gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3/land_sea_mask/{k}.0.0', timeout=60); r.raise_for_status()
    np.save(lsm_p, np.frombuffer(Blosc().decode(r.content), '<f4').reshape(721, 1440))
lsm = np.load(lsm_p); land = lsm >= .5
# (land in Natural Earth's outline that ERA5's coarse mask misses, small islands and capes, counts as shore; past two cells
# of either the sea is left empty)
from PIL import Image
ne = np.asarray(Image.open(f'{B}/land.png').resize((1440, 720), Image.BOX)) > 8
ne = np.vstack([ne, ne[-1:]]); keep = nd.binary_dilation(ne | roll(land), iterations=2)
idx = nd.distance_transform_edt(~roll(land), return_distances=False, return_indices=True)
shore = lambda a: np.where(keep, a[tuple(idx)], np.nan)
SNOW = 4.5  # cm in ERA5: the depth whose share of white Christmases matches stations measuring 2.5 cm (1 inch, NOAA's line) best (py/threshold.py)
ys = [int(os.path.basename(f)[:4]) for f in sorted(glob.glob(f'{B}/raw/era5/[12]*.npz')) if 'tmp' not in f]
S = np.zeros((len(ys), 721, 1440), bool); X = np.zeros((len(ys), 721, 1440), 'f4'); N = np.zeros_like(X)
for i, y in enumerate(ys):
    z = np.load(f'{B}/raw/era5/{y}.npz'); S[i] = roll(z['snow'] >= SNOW * 10); X[i] = roll(z['tmax']) / 100; N[i] = roll(z['tmin']) / 100
save('snowp', shore(S.mean(0) * 100)); save('tmean', shore(X.mean(0))); save('trec', shore(X.max(0))); save('nrec', shore(N.min(0)))
np.savez_compressed(f'{B}/work/years.npz', ys=ys, snowdays=S.sum(0), land=roll(land))
meta = {'years': [ys[0], ys[-1], len(ys)], 'snow_cm': SNOW}
if os.path.exists(f'{B}/raw/fc/gefs.npz'):   # this year's forecast: the medians of the 31 runs
    e = np.load(f'{B}/raw/fc/gefs.npz'); save('snow26', shore(roll(e['snow_med']))); save('t26', shore(roll(e['tmax_med']))); meta['forecast'] = json.load(open(f'{B}/raw/fc/meta.json'))
json.dump(meta, open(f'{O}/meta.json', 'w')); print(meta['years'])
