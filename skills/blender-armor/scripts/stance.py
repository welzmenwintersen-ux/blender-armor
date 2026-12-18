"""Ankle-locked two-segment fitting for a static stance. No Blender data is changed."""
from math import acos, degrees, dist, fsum, hypot, isfinite, sqrt, ulp


def _vec(value, name):
    try:
        point = tuple(float(x) for x in value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must contain three numbers") from exc
    if len(point) != 3 or not all(map(isfinite, point)):
        raise ValueError(f"{name} must contain three finite numbers")
    return point


def _add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _mul(p, k):
    return tuple(x * k for x in p)


def _dot(a, b):
    return fsum(x * y for x, y in zip(a, b))


def _off_axis(point, start, unit):
    v = _sub(point, start)
    return _sub(v, _mul(unit, _dot(v, unit)))


def fit_leg(hip, knee, ankle, *, shift=(0, 0, 0), thigh=1.0, shin=1.0, pole=None):
    """Solve in one space, preserving the ankle. Scales are ratios, not lengths.

    shift is the hip translation. An explicit pole is a point on the preferred
    knee side, not a direction. Without one, prefer the old flexion plane.
    The solution never writes to parents, child transforms or meshes.
    """
    h, k, a = (_vec(p, name) for p, name in
               [(hip, "hip"), (knee, "knee"), (ankle, "ankle")])
    delta = _vec(shift, "shift")
    if pole is not None:
        pole = _vec(pole, "pole")
    old = (dist(h, k), dist(k, a))
    t, s = float(thigh) * old[0], float(shin) * old[1]
    if not all(isfinite(x) and x > 0 for x in (*old, t, s)):
        raise ValueError("Leg segments and scales must be positive and finite")
    h1 = _add(h, delta)
    d = dist(a, h1)
    tol = 1e-10 * max(s, t)
    if not isfinite(d) or d <= tol:
        raise ValueError("The new hip and ankle must be distinct")
    if d > s + t + tol or d < abs(s - t) - tol:
        raise ValueError(f"Unreachable hip distance {d:g}, feasible range [{abs(s-t):g}, {s+t:g}]")
    axis = _mul(_sub(h1, a), 1 / d)
    along = (d*d + (s-t)*(s+t)) / (2*d)
    center = _add(a, _mul(axis, along))
    # Factored triangle area avoids cancellation at the fully extended limit.
    area4_sq = (s+t+d) * (s+t-d) * (d+s-t) * (d+t-s)
    radius = sqrt(max(0.0, area4_sq)) / (2*d)
    # Rounding can create a spurious bend of order sqrt(machine epsilon).
    tangent = min(abs(d-(s+t)), abs(d-abs(s-t))) <= 16 * ulp(max(d, s, t))
    if tangent or radius <= tol:
        k1, guide = center, "tangent"
    else:
        if pole is None:
            d0 = dist(h, a)
            if d0 <= 1e-10 * max(old):
                raise ValueError("Coincident initial hip and ankle, supply a pole")
            normal = _mul(_sub(h, a), 1 / d0)
            if hypot(*_off_axis(k, a, normal)) < 1e-6 * max(old):
                raise ValueError("Initial leg is straight or folded, supply a pole")
            pole = _add(k, _mul(delta, 0.5))
            guide = "previous"
        else:
            guide = "pole"
        transverse = _off_axis(pole, a, axis)
        span = hypot(*transverse)
        if span <= 1e-9 * max(s, t, dist(pole, a)):
            raise ValueError("Ambiguous knee plane, supply a pole off the hip-ankle axis")
        k1 = _add(center, _mul(transverse, radius / span))
    solved = (dist(h1, k1), dist(k1, a))
    if max(abs(solved[0]-t), abs(solved[1]-s)) > 8*tol:
        raise ArithmeticError("Numerical precision lost. Use coordinates closer to the origin")
    if guide == "tangent":
        angle = 0.0 if d >= max(s, t) else 180.0
    else:
        angle = degrees(acos(min(1.0, max(-1.0, (d*d - s*s - t*t) / (2*s*t)))))
    return dict(hip=h1, knee=k1, ankle=a, before=old, after=solved,
                knee_shift=_sub(k1, k), flexion_deg=angle, guide=guide)


def span_weight(position, start, end, *, feather=0.14):
    """Weight for small axial corrections. Rigid ends with a smooth linear middle.

    position, start and end are distances along the OLD shaft. Interpolate the
    two WORLD translation vectors with this weight. Keep attached hardware rigid.
    """
    p, a, b, f = map(float, (position, start, end, feather))
    if not all(map(isfinite, (p, a, b, f))) or b <= a or not 0 < f <= 0.5:
        raise ValueError("Use finite start < end and 0 < feather <= 0.5")
    x = min(1.0, max(0.0, (p - a) / (b - a)))
    if x < f:
        return x*x / (2*f*(1-f))
    if x > 1-f:
        return 1 - (1-x)**2 / (2*f*(1-f))
    return (x - f/2) / (1-f)
