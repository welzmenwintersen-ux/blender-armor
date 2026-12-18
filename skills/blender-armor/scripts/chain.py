"""Check the path of a simple chain using closed polygonal centrelines and NumPy.

Input order is the physical chain order, including end eyes when appropriate.
This tests linking, not mesh penetration, bead contact or simulated motion.
"""
import math
import numpy as np


def _dot(u, v):
    return np.einsum("...i,...i->...", u, v)


def _curve(raw):
    p = np.asarray(raw, dtype=float)
    if p.ndim != 2 or p.shape[1] != 3 or not np.isfinite(p).all():
        raise ValueError("Supply finite N x 3 centreline points for each closed ring")
    if len(p) and np.array_equal(p[0], p[-1]):
        p = p[:-1]
    if len(p) < 3:
        raise ValueError("Each loop needs at least three distinct points")
    d = np.roll(p, -1, axis=0) - p
    lengths = np.linalg.norm(d, axis=1)
    scale = float(np.linalg.norm(np.ptp(p, axis=0)))
    if np.any(lengths <= 1e-10 * scale):
        raise ValueError("A centreline contains a zero or numerically short edge")
    unit = d / lengths[:, None]
    if np.any(np.linalg.norm(unit + np.roll(unit, 1, axis=0), axis=1) < 1e-9):
        raise ValueError("A centreline doubles back on itself")
    return p, d, scale


def _nearest(vector, edge):
    t = np.clip(_dot(vector, edge) / _dot(edge, edge), 0., 1.)
    q = vector - t[..., None] * edge
    return _dot(q, q)


def _gap2(r, u, v):
    # Minimum from endpoints to opposite segments, plus interior common normals.
    # Both loops are closed, but including both endpoints allows self-pair masking.
    best = np.minimum.reduce([_nearest(r, v), _nearest(r+u, v),
                              _nearest(-r, u), _nearest(v-r, u)])
    n = np.cross(u, v)
    den = _dot(n, n)
    valid = den > 1e-24 * _dot(u, u) * _dot(v, v)
    a = _dot(np.cross(v, r), n)
    b = _dot(np.cross(u, r), n)
    valid &= (a >= 0) & (a <= den) & (b >= 0) & (b <= den)
    height2 = np.full_like(den, np.inf)
    np.divide(_dot(r, n)**2, den, where=valid, out=height2)
    return np.minimum(best, height2)


def _unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


def _angle(a, b, c):
    num = _dot(a, np.cross(b, c))
    den = 1.0 + _dot(a, b) + _dot(b, c) + _dot(c, a)
    return 2 * np.arctan2(num, den)


def _compare(left, right, same=False):
    p, dp, size = left
    q, dq, size2 = right
    eps = max(size, size2) * 1e-8
    nearest, areas = math.inf, []
    # Bound temporary storage even for finely sampled paths.
    step = max(1, 65536 // len(q))
    for start in range(0, len(p), step):
        stop = min(start + step, len(p))
        r = p[start:stop, None] - q[None]
        u, v = dp[start:stop, None], dq[None]
        dist2 = _gap2(r, u, v)
        if same:
            gap = np.abs(np.arange(start, stop)[:, None] - np.arange(len(p))[None])
            dist2[(gap <= 1) | (gap == len(p)-1)] = np.inf
        nearest = min(nearest, math.sqrt(float(dist2.min())))
        if nearest <= eps:
            return None, nearest
        if not same:
            # Gauss integral of two segments as the oriented area of a spherical quad.
            a, b, c, d = (_unit(x) for x in (r, r+u, r+u-v, r-v))
            areas.append(float((_angle(a, b, c) + _angle(a, c, d)).sum()))
    degree = abs(math.fsum(areas)) / (4 * math.pi)
    if abs(degree - round(degree)) > 1e-5:
        return None, nearest
    return round(degree), nearest


def audit_chain(loops, *, radii=None):
    """Check consecutive simple links and detect unintended non-neighbour links.

    Return zero-based indices. 'link' is an absolute linking number. None means
    contact or numerical ambiguity. Optional radii must describe circular tubes,
    one positive radius per centreline, in the same units as the points.
    """
    curves = [_curve(seq) for seq in loops]
    n = len(curves)
    if n < 2:
        raise ValueError("Supply two or more rings in chain order")
    if radii is not None:
        radii = [float(r) for r in radii]
        if len(radii) != n or not all(math.isfinite(r) and r > 0 for r in radii):
            raise ValueError("Supply one positive finite tube radius per ring")
    bounds = [(c[0].min(axis=0), c[0].max(axis=0)) for c in curves]
    neighbours, issues = [], []
    for i, curve in enumerate(curves):
        if _compare(curve, curve, same=True)[0] is None:
            raise ValueError(f"Self-crossing or ambiguous centreline at ring {i}")
        for j in range(i+1, n):
            width = 0.0 if radii is None else radii[i] + radii[j]
            adjacent = j == i+1
            lo, hi = bounds[i]
            a, b = bounds[j]
            if not adjacent and (np.any(hi + width < a) or np.any(b + width < lo)):
                continue
            link, distance = _compare(curve, curves[j])
            record = dict(pair=[i, j], link=link, centreline_distance=distance)
            if radii is not None:
                record["tube_gap"] = distance - width
            if adjacent:
                neighbours.append(record)
            if link != int(adjacent) or distance <= width:
                issues.append(record)
    return dict(rings=n, neighbours=neighbours, issues=issues)
