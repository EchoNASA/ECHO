import numpy as np

CLEAR, WATER, HAZE, SNOW, TOPO_SHADOW, CLOUD_SHADOW, CLOUD, NODATA = 0, 1, 2, 3, 4, 5, 6, 255
USABLE = (CLEAR, WATER)

_SCL = np.full(256, NODATA, np.uint8)
for _v, _c in {2: TOPO_SHADOW, 3: CLOUD_SHADOW, 4: CLEAR, 5: CLEAR, 6: WATER, 7: HAZE,
               8: CLOUD, 9: CLOUD, 10: HAZE, 11: SNOW}.items():
    _SCL[_v] = _c


def from_s2_scl(scl):
    return _SCL[np.asarray(scl).astype(np.uint8)]


def from_landsat_qa_pixel(qa):
    qa = np.asarray(qa).astype(np.uint16)

    def bit(n):
        return ((qa >> n) & 1) == 1

    out = np.full(qa.shape, CLEAR, np.uint8)
    out[bit(7)] = WATER  # lowest precedence first; later assignments win
    out[bit(2)] = HAZE
    out[bit(5)] = SNOW
    out[bit(4)] = CLOUD_SHADOW
    out[bit(1) | bit(3)] = CLOUD
    out[bit(0)] = NODATA
    return out


def usable(q):
    return np.isin(q, USABLE)


def fractions(q, region):
    v = q[region]
    n = max(v.size, 1)
    return {
        "cloud": float((v == CLOUD).sum() / n),
        "shadow": float(np.isin(v, (CLOUD_SHADOW, TOPO_SHADOW)).sum() / n),
        "snow": float((v == SNOW).sum() / n),
        "haze": float((v == HAZE).sum() / n),
        "nodata": float((v == NODATA).sum() / n),
    }
