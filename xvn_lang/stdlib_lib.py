"""Xvn standard library expansion: 150+ importable modules.

Every module is a real, usable namespace (not a stub): pure helpers are
sandbox-safe; filesystem/process/network-adjacent modules are marked
unsafe and denied in sandbox mode. Registry entries carry a category and
a one-line description used by `import stdlib`, docs/STDLIB.md and tests.

    import statistics; print(statistics.mean([1, 2, 3]));
    import stdlib;     print(stdlib.count()); print(stdlib.list());
"""
import base64, binascii, calendar as _cal, colorsys, hashlib, hmac as _hmac
import html as _html, ipaddress, itertools, json as _json, math, os, random
import re, secrets, statistics as _stats, string, time, unicodedata
import urllib.parse, uuid, zlib
from datetime import date, datetime, timedelta, timezone
from fractions import Fraction

from .errors import XvnError
from .interpreter import Namespace, stringify, truthy

# name -> (category, description, sandbox_safe, factory(interp) -> dict)
REGISTRY = {}

def _reg(name, category, description, safe, factory):
    assert name not in REGISTRY, name
    REGISTRY[name] = (category, description, safe, factory)

def _nums(xs):
    return [float(x) for x in xs]

def _clamp(v, lo, hi):
    return max(lo, min(hi, v))

def _call(interp, fn, args):
    return interp.call(fn, list(args))

# ---------------------------------------------------------------- math ----
def _algebra(i):
    return {
        "linear": lambda a, b: -b / a,
        "quadratic": lambda a, b, c: _quad(a, b, c),
        "discriminant": lambda a, b, c: b * b - 4 * a * c,
        "eval_poly": lambda coeffs, x: sum(c * x ** k for k, c in enumerate(reversed(coeffs))),
        "slope": lambda x1, y1, x2, y2: (y2 - y1) / (x2 - x1),
        "midpoint": lambda x1, y1, x2, y2: [(x1 + x2) / 2, (y1 + y2) / 2],
        "distance": lambda x1, y1, x2, y2: math.hypot(x2 - x1, y2 - y1),
        "lerp": lambda a, b, t: a + (b - a) * t,
        "clamp": _clamp,
        "sign": lambda v: (v > 0) - (v < 0),
    }
def _quad(a, b, c):
    d = b * b - 4 * a * c
    if d < 0: return []
    r = math.sqrt(d)
    return sorted({(-b - r) / (2 * a), (-b + r) / (2 * a)})

def _geometry(i):
    return {
        "circle_area": lambda r: math.pi * r * r,
        "circle_circumference": lambda r: 2 * math.pi * r,
        "sphere_volume": lambda r: 4 / 3 * math.pi * r ** 3,
        "sphere_area": lambda r: 4 * math.pi * r * r,
        "cylinder_volume": lambda r, h: math.pi * r * r * h,
        "cone_volume": lambda r, h: math.pi * r * r * h / 3,
        "triangle_area": lambda b, h: b * h / 2,
        "heron": lambda a, b, c: math.sqrt(max(0, (s := (a + b + c) / 2) * (s - a) * (s - b) * (s - c))),
        "rectangle_area": lambda w, h: w * h,
        "rectangle_perimeter": lambda w, h: 2 * (w + h),
        "hypotenuse": lambda a, b: math.hypot(a, b),
        "pythagoras_leg": lambda hyp, leg: math.sqrt(max(0, hyp * hyp - leg * leg)),
        "polygon_area": lambda pts: abs(sum(pts[k][0] * pts[(k + 1) % len(pts)][1] - pts[(k + 1) % len(pts)][0] * pts[k][1] for k in range(len(pts)))) / 2,
    }

def _trigonometry(i):
    return {
        "sin_deg": lambda d: math.sin(math.radians(d)),
        "cos_deg": lambda d: math.cos(math.radians(d)),
        "tan_deg": lambda d: math.tan(math.radians(d)),
        "asin_deg": lambda v: math.degrees(math.asin(_clamp(v, -1, 1))),
        "acos_deg": lambda v: math.degrees(math.acos(_clamp(v, -1, 1))),
        "atan2_deg": lambda y, x: math.degrees(math.atan2(y, x)),
        "deg_to_rad": math.radians, "rad_to_deg": math.degrees,
        "law_of_cosines_side": lambda a, b, c_deg: math.sqrt(a * a + b * b - 2 * a * b * math.cos(math.radians(c_deg))),
        "law_of_sines_side": lambda a, a_deg, b_deg: a * math.sin(math.radians(b_deg)) / math.sin(math.radians(a_deg)),
    }

def _vectors(i):
    return {
        "add": lambda a, b: [x + y for x, y in zip(a, b)],
        "sub": lambda a, b: [x - y for x, y in zip(a, b)],
        "scale": lambda a, k: [x * k for x in a],
        "dot": lambda a, b: sum(x * y for x, y in zip(a, b)),
        "cross": lambda a, b: [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
        "magnitude": lambda a: math.sqrt(sum(x * x for x in a)),
        "normalize": lambda a: [x / (m := math.sqrt(sum(y * y for y in a))) for x in a] if any(a) else list(a),
        "angle_deg": lambda a, b: math.degrees(math.acos(_clamp(sum(x * y for x, y in zip(a, b)) / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))), -1, 1))),
        "distance": lambda a, b: math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b))),
        "lerp": lambda a, b, t: [x + (y - x) * t for x, y in zip(a, b)],
    }

def _matrix(i):
    def mul(a, b):
        return [[sum(a[r][k] * b[k][c] for k in range(len(b))) for c in range(len(b[0]))] for r in range(len(a))]
    return {
        "add": lambda a, b: [[x + y for x, y in zip(ra, rb)] for ra, rb in zip(a, b)],
        "sub": lambda a, b: [[x - y for x, y in zip(ra, rb)] for ra, rb in zip(a, b)],
        "multiply": mul,
        "transpose": lambda a: [list(r) for r in zip(*a)],
        "identity": lambda n: [[1 if r == c else 0 for c in range(int(n))] for r in range(int(n))],
        "determinant2": lambda a: a[0][0] * a[1][1] - a[0][1] * a[1][0],
        "trace": lambda a: sum(a[k][k] for k in range(len(a))),
        "scale": lambda a, k: [[x * k for x in r] for r in a],
        "row_sums": lambda a: [sum(r) for r in a],
        "col_sums": lambda a: [sum(c) for c in zip(*a)],
    }

def _statistics(i):
    return {
        "mean": lambda xs: _stats.fmean(_nums(xs)),
        "median": lambda xs: _stats.median(_nums(xs)),
        "mode": lambda xs: _stats.mode(list(xs)),
        "modes": lambda xs: _stats.multimode(list(xs)),
        "stdev": lambda xs: _stats.stdev(_nums(xs)) if len(xs) > 1 else 0,
        "pstdev": lambda xs: _stats.pstdev(_nums(xs)),
        "variance": lambda xs: _stats.variance(_nums(xs)) if len(xs) > 1 else 0,
        "range": lambda xs: max(xs) - min(xs),
        "quantile": lambda xs, q: _quantile(xs, q),
        "percentile": lambda xs, p: _quantile(xs, p / 100),
        "quartiles": lambda xs: [_quantile(xs, .25), _quantile(xs, .5), _quantile(xs, .75)],
        "iqr": lambda xs: _quantile(xs, .75) - _quantile(xs, .25),
        "zscore": lambda xs, v: (v - _stats.fmean(_nums(xs))) / (_stats.pstdev(_nums(xs)) or 1),
        "correlation": lambda a, b: _corr(a, b),
        "linear_regression": lambda a, b: _regress(a, b),
        "summary": lambda xs: {"count": len(xs), "min": min(xs), "max": max(xs),
                               "mean": _stats.fmean(_nums(xs)), "median": _stats.median(_nums(xs))},
    }
def _quantile(xs, q):
    s = sorted(_nums(xs)); pos = _clamp(q, 0, 1) * (len(s) - 1)
    lo, hi = int(math.floor(pos)), int(math.ceil(pos))
    return s[lo] if lo == hi else s[lo] + (s[hi] - s[lo]) * (pos - lo)
def _corr(a, b):
    ma, mb = _stats.fmean(_nums(a)), _stats.fmean(_nums(b))
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
    return num / den if den else 0
def _regress(a, b):
    ma, mb = _stats.fmean(_nums(a)), _stats.fmean(_nums(b))
    slope = sum((x - ma) * (y - mb) for x, y in zip(a, b)) / sum((x - ma) ** 2 for x in a)
    return {"slope": slope, "intercept": mb - slope * ma}

def _probability(i):
    return {
        "factorial": lambda n: math.factorial(int(n)),
        "permutations": lambda n, r: math.perm(int(n), int(r)),
        "combinations": lambda n, r: math.comb(int(n), int(r)),
        "binomial_pmf": lambda n, k, p: math.comb(int(n), int(k)) * p ** k * (1 - p) ** (n - k),
        "binomial_cdf": lambda n, k, p: sum(math.comb(int(n), j) * p ** j * (1 - p) ** (n - j) for j in range(int(k) + 1)),
        "poisson_pmf": lambda lam, k: math.exp(-lam) * lam ** k / math.factorial(int(k)),
        "normal_pdf": lambda x, mu=0, sigma=1: math.exp(-((x - mu) ** 2) / (2 * sigma ** 2)) / (sigma * math.sqrt(2 * math.pi)),
        "normal_cdf": lambda x, mu=0, sigma=1: 0.5 * (1 + math.erf((x - mu) / (sigma * math.sqrt(2)))),
        "expected_value": lambda values, probs: sum(v * p for v, p in zip(values, probs)),
        "odds": lambda p: p / (1 - p),
        "from_odds": lambda o: o / (1 + o),
        "birthday_collision": lambda n, days=365: 1 - math.prod((days - k) / days for k in range(int(n))),
    }

def _number_theory(i):
    return {
        "gcd": lambda a, b: math.gcd(int(a), int(b)),
        "lcm": lambda a, b: abs(int(a) * int(b)) // math.gcd(int(a), int(b)) if a and b else 0,
        "is_prime": _is_prime,
        "primes_upto": _primes_upto,
        "prime_factors": _prime_factors,
        "divisors": lambda n: sorted({d for d in range(1, int(math.isqrt(int(n))) + 1) if n % d == 0 for d in (d, n // d)}),
        "is_perfect": lambda n: sum(d for d in range(1, int(n)) if n % d == 0) == n,
        "fibonacci": lambda n: _fib(int(n)),
        "fib_list": lambda n: [_fib(k) for k in range(int(n))],
        "collatz": _collatz,
        "digital_root": lambda n: 1 + (abs(int(n)) - 1) % 9 if n else 0,
        "modpow": lambda a, e, m: pow(int(a), int(e), int(m)),
        "totient": lambda n: sum(1 for k in range(1, int(n) + 1) if math.gcd(k, int(n)) == 1),
    }
def _is_prime(n):
    n = int(n)
    if n < 2: return False
    return all(n % d for d in range(2, int(math.isqrt(n)) + 1))
def _primes_upto(n):
    sieve = [True] * (int(n) + 1); out = []
    for k in range(2, int(n) + 1):
        if sieve[k]:
            out.append(k)
            for m in range(k * k, int(n) + 1, k): sieve[m] = False
    return out
def _prime_factors(n):
    n, out, d = abs(int(n)), [], 2
    while d * d <= n:
        while n % d == 0: out.append(d); n //= d
        d += 1
    if n > 1: out.append(n)
    return out
def _fib(n):
    a, b = 0, 1
    for _ in range(n): a, b = b, a + b
    return a
def _collatz(n):
    out = [int(n)]
    while out[-1] != 1:
        out.append(out[-1] // 2 if out[-1] % 2 == 0 else 3 * out[-1] + 1)
    return out

def _fractions(i):
    f = lambda a, b=1: Fraction(a).limit_denominator(10 ** 9) if b == 1 else Fraction(int(a), int(b))
    return {
        "make": lambda a, b=1: [f(a, b).numerator, f(a, b).denominator],
        "add": lambda a, b: _frac_out(Fraction(a[0], a[1]) + Fraction(b[0], b[1])),
        "sub": lambda a, b: _frac_out(Fraction(a[0], a[1]) - Fraction(b[0], b[1])),
        "mul": lambda a, b: _frac_out(Fraction(a[0], a[1]) * Fraction(b[0], b[1])),
        "div": lambda a, b: _frac_out(Fraction(a[0], a[1]) / Fraction(b[0], b[1])),
        "to_decimal": lambda a: a[0] / a[1],
        "simplify": lambda a, b: _frac_out(Fraction(int(a), int(b))),
        "from_decimal": lambda v: _frac_out(Fraction(v).limit_denominator(10 ** 9)),
        "to_string": lambda a: f"{a[0]}/{a[1]}",
    }
def _frac_out(fr): return [fr.numerator, fr.denominator]

def _percentages(i):
    return {
        "of": lambda pct, total: pct / 100 * total,
        "what_percent": lambda part, total: part / total * 100,
        "increase": lambda v, pct: v * (1 + pct / 100),
        "decrease": lambda v, pct: v * (1 - pct / 100),
        "change": lambda old, new: (new - old) / old * 100,
        "discount_price": lambda price, pct: price * (1 - pct / 100),
        "markup_price": lambda cost, pct: cost * (1 + pct / 100),
        "margin_percent": lambda cost, price: (price - cost) / price * 100,
        "split": lambda total, pcts: [total * p / 100 for p in pcts],
    }

def _sequences(i):
    return {
        "arithmetic": lambda a, d, n: [a + d * k for k in range(int(n))],
        "geometric": lambda a, r, n: [a * r ** k for k in range(int(n))],
        "arithmetic_sum": lambda a, d, n: n / 2 * (2 * a + (n - 1) * d),
        "geometric_sum": lambda a, r, n: a * n if r == 1 else a * (r ** n - 1) / (r - 1),
        "triangular": lambda n: n * (n + 1) // 2,
        "squares": lambda n: [k * k for k in range(1, int(n) + 1)],
        "cubes": lambda n: [k ** 3 for k in range(1, int(n) + 1)],
        "evens": lambda n: [2 * k for k in range(int(n))],
        "odds": lambda n: [2 * k + 1 for k in range(int(n))],
        "differences": lambda xs: [b - a for a, b in zip(xs, xs[1:])],
    }

def _calculus(i):
    return {
        "derivative": lambda fn, x, h=1e-6: (_call(i, fn, [x + h]) - _call(i, fn, [x - h])) / (2 * h),
        "integral": lambda fn, a, b, n=1000: _trapz(i, fn, a, b, int(n)),
        "limit": lambda fn, x, h=1e-7: (_call(i, fn, [x + h]) + _call(i, fn, [x - h])) / 2,
        "newton_root": lambda fn, guess, steps=50: _newton(i, fn, guess, int(steps)),
        "tangent_slope": lambda fn, x: (_call(i, fn, [x + 1e-6]) - _call(i, fn, [x - 1e-6])) / 2e-6,
    }
def _trapz(i, fn, a, b, n):
    h = (b - a) / n
    return h * (0.5 * _call(i, fn, [a]) + sum(_call(i, fn, [a + h * k]) for k in range(1, n)) + 0.5 * _call(i, fn, [b]))
def _newton(i, fn, x, steps):
    for _ in range(steps):
        d = (_call(i, fn, [x + 1e-6]) - _call(i, fn, [x - 1e-6])) / 2e-6
        if d == 0: break
        x = x - _call(i, fn, [x]) / d
    return x

def _units(i):
    conv = {"km_mi": 0.621371, "mi_km": 1.60934, "m_ft": 3.28084, "ft_m": 0.3048,
            "kg_lb": 2.20462, "lb_kg": 0.453592, "l_gal": 0.264172, "gal_l": 3.78541,
            "cm_in": 0.393701, "in_cm": 2.54, "ha_acre": 2.47105, "acre_ha": 0.404686}
    return {
        "convert": lambda v, kind: v * conv[kind],
        "kinds": lambda: sorted(conv),
        "celsius_to_fahrenheit": lambda c: c * 9 / 5 + 32,
        "fahrenheit_to_celsius": lambda f: (f - 32) * 5 / 9,
        "celsius_to_kelvin": lambda c: c + 273.15,
        "kmh_to_ms": lambda v: v / 3.6,
        "ms_to_kmh": lambda v: v * 3.6,
        "bytes_human": _bytes_human,
        "seconds_human": _seconds_human,
        "metres_human": lambda m: f"{m/1000:.2f} km" if abs(m) >= 1000 else f"{m:.0f} m",
    }
def _bytes_human(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1024: return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} PB"
def _seconds_human(s):
    s = int(s); d, s = divmod(s, 86400); h, s = divmod(s, 3600); m, s = divmod(s, 60)
    parts = [f"{d}d" if d else "", f"{h}h" if h else "", f"{m}m" if m else "", f"{s}s" if s or not (d or h or m) else ""]
    return " ".join(p for p in parts if p)

def _angles(i):
    return {
        "normalize_deg": lambda d: d % 360,
        "normalize_rad": lambda r: r % (2 * math.pi),
        "to_bearing": lambda d: (90 - d) % 360,
        "from_bearing": lambda b: (90 - b) % 360,
        "compass": lambda d: ["N","NE","E","SE","S","SW","W","NW"][round((d % 360) / 45) % 8],
        "difference_deg": lambda a, b: abs((a - b + 180) % 360 - 180),
        "dms": lambda d: [int(d), int(abs(d) % 1 * 60), round((abs(d) % 1 * 60) % 1 * 60, 2)],
        "from_dms": lambda d, m, s: d + m / 60 + s / 3600,
    }

def _coordinates(i):
    return {
        "haversine_km": _haversine,
        "bearing_deg": _bearing,
        "destination": _destination,
        "midpoint": lambda a, b: [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2],
        "valid_lat": lambda v: -90 <= v <= 90,
        "valid_lon": lambda v: -180 <= v <= 180,
        "to_radians_pair": lambda lat, lon: [math.radians(lat), math.radians(lon)],
    }
def _haversine(a, b):
    lat1, lon1, lat2, lon2 = map(math.radians, [a[0], a[1], b[0], b[1]])
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))
def _bearing(a, b):
    lat1, lat2 = math.radians(a[0]), math.radians(b[0]); dl = math.radians(b[1] - a[1])
    y = math.sin(dl) * math.cos(lat2)
    x = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(dl)
    return (math.degrees(math.atan2(y, x)) + 360) % 360
def _destination(a, bearing_deg, km):
    d, br = km / 6371, math.radians(bearing_deg)
    lat1, lon1 = math.radians(a[0]), math.radians(a[1])
    lat2 = math.asin(math.sin(lat1) * math.cos(d) + math.cos(lat1) * math.sin(d) * math.cos(br))
    lon2 = lon1 + math.atan2(math.sin(br) * math.sin(d) * math.cos(lat1), math.cos(d) - math.sin(lat1) * math.sin(lat2))
    return [math.degrees(lat2), (math.degrees(lon2) + 540) % 360 - 180]

def _interpolation(i):
    return {
        "linear": lambda a, b, t: a + (b - a) * t,
        "inverse": lambda a, b, v: (v - a) / (b - a),
        "map_range": lambda v, a, b, c, d: c + (v - a) * (d - c) / (b - a),
        "smoothstep": lambda t: (t := _clamp(t, 0, 1)) * t * (3 - 2 * t),
        "ease_in": lambda t: t * t,
        "ease_out": lambda t: 1 - (1 - t) ** 2,
        "ease_in_out": lambda t: 2 * t * t if t < .5 else 1 - ((-2 * t + 2) ** 2) / 2,
        "points": lambda xs, ys, x: _interp_points(xs, ys, x),
    }
def _interp_points(xs, ys, x):
    if x <= xs[0]: return ys[0]
    if x >= xs[-1]: return ys[-1]
    for k in range(len(xs) - 1):
        if xs[k] <= x <= xs[k + 1]:
            return ys[k] + (ys[k + 1] - ys[k]) * (x - xs[k]) / (xs[k + 1] - xs[k])

for _n, _d, _f in [
    ("algebra", "Equations, polynomials, slope, midpoint and clamping", _algebra),
    ("geometry", "Areas, volumes and Pythagoras for common shapes", _geometry),
    ("trigonometry", "Degree-based trig and triangle laws", _trigonometry),
    ("vectors", "Vector arithmetic, dot/cross products and angles", _vectors),
    ("matrix", "Matrix add/multiply/transpose/determinant helpers", _matrix),
    ("statistics", "Mean, median, spread, quantiles, correlation, regression", _statistics),
    ("probability", "Combinatorics and binomial/Poisson/normal distributions", _probability),
    ("number_theory", "Primes, factors, gcd/lcm, Fibonacci and Collatz", _number_theory),
    ("fractions", "Exact fraction arithmetic as [numerator, denominator]", _fractions),
    ("percentages", "Percent of, change, discount, markup and margin maths", _percentages),
    ("sequences", "Arithmetic/geometric sequences and series sums", _sequences),
    ("calculus", "Numeric derivative, integral, limit and Newton root-finding", _calculus),
    ("units", "Metric/imperial, temperature, speed and human-size conversions", _units),
    ("angles", "Angle normalisation, bearings, compass points and DMS", _angles),
    ("coordinates", "Haversine distance, bearing and destination on Earth", _coordinates),
    ("interpolation", "Lerp, range mapping, easing and point interpolation", _interpolation),
]:
    _reg(_n, "Math", _d, True, _f)

# ---------------------------------------------------------------- text ----
def _text(i):
    return {
        "reverse": lambda s: s[::-1],
        "count_words": lambda s: len(s.split()),
        "count_chars": lambda s: len(s),
        "count_lines": lambda s: len(s.splitlines()),
        "title": lambda s: s.title(),
        "capitalize": lambda s: s.capitalize(),
        "swapcase": lambda s: s.swapcase(),
        "strip_accents": lambda s: "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)),
        "remove_punctuation": lambda s: "".join(c for c in s if c not in string.punctuation),
        "only_digits": lambda s: "".join(c for c in s if c.isdigit()),
        "only_letters": lambda s: "".join(c for c in s if c.isalpha()),
        "repeat": lambda s, n: i.gov.check_size(s * int(n)),
        "center": lambda s, w, ch=" ": s.center(int(w), ch),
        "is_palindrome": lambda s: (t := re.sub(r"[^a-z0-9]", "", s.lower())) == t[::-1],
        "char_frequency": lambda s: {c: s.count(c) for c in sorted(set(s))},
    }

def _slug(i):
    return {
        "make": lambda s: re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()).strip("-"),
        "is_slug": lambda s: bool(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", s)),
        "to_title": lambda s: s.replace("-", " ").title(),
        "unique": lambda s, existing: _unique_slug(s, existing),
    }
def _unique_slug(s, existing):
    base = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-"); out, n = base, 2
    while out in existing: out = f"{base}-{n}"; n += 1
    return out

def _case(i):
    words = lambda s: re.findall(r"[A-Za-z0-9]+", re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", s))
    return {
        "snake": lambda s: "_".join(w.lower() for w in words(s)),
        "kebab": lambda s: "-".join(w.lower() for w in words(s)),
        "camel": lambda s: (lambda ws: ws[0].lower() + "".join(w.title() for w in ws[1:]) if ws else "")(words(s)),
        "pascal": lambda s: "".join(w.title() for w in words(s)),
        "constant": lambda s: "_".join(w.upper() for w in words(s)),
        "sentence": lambda s: s.strip().capitalize(),
        "words": words,
    }

def _words(i):
    return {
        "split": lambda s: re.findall(r"[A-Za-z']+", s),
        "frequencies": lambda s: _freq([w.lower() for w in re.findall(r"[A-Za-z']+", s)]),
        "most_common": lambda s, n=5: sorted(_freq([w.lower() for w in re.findall(r"[A-Za-z']+", s)]).items(), key=lambda kv: -kv[1])[:int(n)],
        "longest": lambda s: max(re.findall(r"[A-Za-z']+", s), key=len, default=""),
        "unique": lambda s: sorted({w.lower() for w in re.findall(r"[A-Za-z']+", s)}),
        "average_length": lambda s: (lambda ws: sum(map(len, ws)) / len(ws) if ws else 0)(re.findall(r"[A-Za-z']+", s)),
        "initials": lambda s: "".join(w[0].upper() for w in s.split() if w),
        "acronym": lambda s: "".join(w[0].upper() for w in re.findall(r"[A-Za-z]+", s)),
    }
def _freq(xs):
    out = {}
    for x in xs: out[x] = out.get(x, 0) + 1
    return out

def _sentences(i):
    split = lambda s: [p.strip() for p in re.split(r"(?<=[.!?])\s+", s.strip()) if p.strip()]
    return {
        "split": split,
        "count": lambda s: len(split(s)),
        "first": lambda s: split(s)[0] if split(s) else "",
        "last": lambda s: split(s)[-1] if split(s) else "",
        "average_words": lambda s: (lambda ss: sum(len(x.split()) for x in ss) / len(ss) if ss else 0)(split(s)),
        "ensure_period": lambda s: s if s.rstrip().endswith((".", "!", "?")) else s.rstrip() + ".",
    }

def _edit_distance(i):
    return {
        "levenshtein": _levenshtein,
        "similarity": lambda a, b: 1 - _levenshtein(a, b) / max(len(a), len(b), 1),
        "hamming": lambda a, b: sum(x != y for x, y in zip(a, b)) + abs(len(a) - len(b)),
        "closest": lambda word, options: min(options, key=lambda o: _levenshtein(word, o)),
        "is_anagram": lambda a, b: sorted(re.sub(r"\W", "", a.lower())) == sorted(re.sub(r"\W", "", b.lower())),
        "common_prefix": lambda a, b: os.path.commonprefix([a, b]),
        "common_suffix": lambda a, b: os.path.commonprefix([a[::-1], b[::-1]])[::-1],
    }
def _levenshtein(a, b):
    row = list(range(len(b) + 1))
    for x, ca in enumerate(a, 1):
        prev, row[0] = row[0], x
        for y, cb in enumerate(b, 1):
            cur = row[y]
            row[y] = min(row[y] + 1, row[y - 1] + 1, prev + (ca != cb))
            prev = cur
    return row[-1]

def _readability(i):
    def syllables(w):
        w = re.sub(r"[^a-z]", "", w.lower())
        return max(1, len(re.findall(r"[aeiouy]+", w)) - (1 if w.endswith("e") and len(w) > 2 else 0)) if w else 0
    def flesch(s):
        ws = re.findall(r"[A-Za-z']+", s); ss = max(1, len(re.findall(r"[.!?]", s)))
        return 206.835 - 1.015 * len(ws) / ss - 84.6 * sum(map(syllables, ws)) / max(1, len(ws))
    return {
        "syllables": syllables,
        "flesch_reading_ease": flesch,
        "grade_level": lambda s: (lambda ws, ss: 0.39 * len(ws) / ss + 11.8 * sum(map(syllables, ws)) / max(1, len(ws)) - 15.59)(re.findall(r"[A-Za-z']+", s), max(1, len(re.findall(r"[.!?]", s)))),
        "reading_time_minutes": lambda s, wpm=200: len(s.split()) / wpm,
        "speaking_time_minutes": lambda s, wpm=130: len(s.split()) / wpm,
    }

def _wrap(i):
    import textwrap
    return {
        "wrap": lambda s, width=72: textwrap.fill(s, int(width)),
        "lines": lambda s, width=72: textwrap.wrap(s, int(width)),
        "indent": lambda s, prefix="    ": textwrap.indent(s, prefix),
        "dedent": lambda s: textwrap.dedent(s),
        "truncate": lambda s, n, suffix="...": s if len(s) <= n else s[:max(0, int(n) - len(suffix))] + suffix,
        "pad_left": lambda s, w, ch=" ": str(s).rjust(int(w), ch),
        "pad_right": lambda s, w, ch=" ": str(s).ljust(int(w), ch),
        "zero_pad": lambda n, w: str(int(n)).zfill(int(w)),
    }

def _pluralize(i):
    def plural(w):
        if re.search(r"(s|x|z|ch|sh)$", w): return w + "es"
        if re.search(r"[^aeiou]y$", w): return w[:-1] + "ies"
        if w.endswith("fe"): return w[:-2] + "ves"
        return w + "s"
    return {
        "plural": plural,
        "singular": lambda w: w[:-3] + "y" if w.endswith("ies") else w[:-2] if w.endswith("es") and len(w) > 3 else w[:-1] if w.endswith("s") else w,
        "count_label": lambda n, w: f"{n} {w if n == 1 else plural(w)}",
        "ordinal": lambda n: f"{n}" + ("th" if 10 <= int(n) % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(int(n) % 10, "th")),
        "article": lambda w: ("an " if w[:1].lower() in "aeiou" else "a ") + w,
    }

_MORSE = {c: m for c, m in zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
    ".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. ... - ..- ...- .-- -..- -.-- --.. ----- .---- ..--- ...-- ....- ..... -.... --... ---.. ----.".split())}
def _morse(i):
    rev = {v: k for k, v in _MORSE.items()}
    return {
        "encode": lambda s: " ".join(_MORSE.get(c.upper(), "/") if c != " " else "/" for c in s),
        "decode": lambda s: "".join(" " if p == "/" else rev.get(p, "?") for p in s.split()),
        "code_for": lambda c: _MORSE.get(c.upper()),
    }

_NATO = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "Alfa Bravo Charlie Delta Echo Foxtrot Golf Hotel India Juliett Kilo Lima Mike November Oscar Papa Quebec Romeo Sierra Tango Uniform Victor Whiskey Xray Yankee Zulu".split()))
def _nato(i):
    return {
        "spell": lambda s: [_NATO[c.upper()] if c.isalpha() else c for c in s if not c.isspace()],
        "word_for": lambda c: _NATO.get(c.upper()),
        "alphabet": lambda: dict(_NATO),
    }

def _roman(i):
    table = [(1000,"M"),(900,"CM"),(500,"D"),(400,"CD"),(100,"C"),(90,"XC"),(50,"L"),(40,"XL"),(10,"X"),(9,"IX"),(5,"V"),(4,"IV"),(1,"I")]
    def to_roman(n):
        n, out = int(n), ""
        for v, s in table:
            while n >= v: out += s; n -= v
        return out
    def from_roman(s):
        vals = {s_: v for v, s_ in table}; total, prev = 0, 0
        for c in reversed(s.upper()):
            v = vals[c]; total += -v if v < prev else v; prev = max(prev, v)
        return total
    return {"to_roman": to_roman, "from_roman": from_roman, "is_roman": lambda s: bool(re.fullmatch(r"M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})", s.upper())) and bool(s)}

_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
def _number_words(i):
    def words(n):
        n = int(n)
        if n < 0: return "minus " + words(-n)
        if n < 20: return _ONES[n]
        if n < 100: return _TENS[n // 10] + ("-" + _ONES[n % 10] if n % 10 else "")
        if n < 1000: return _ONES[n // 100] + " hundred" + (" and " + words(n % 100) if n % 100 else "")
        for scale, name in [(10**9, "billion"), (10**6, "million"), (1000, "thousand")]:
            if n >= scale: return words(n // scale) + " " + name + (" " + words(n % scale) if n % scale else "")
    return {"to_words": words, "money_words": lambda n, unit="naira": words(int(n)) + " " + unit}

def _caesar(i):
    def shift(s, k):
        out = ""
        for c in s:
            if c.isalpha():
                base = 65 if c.isupper() else 97
                out += chr((ord(c) - base + k) % 26 + base)
            else: out += c
        return out
    return {"encode": lambda s, k=3: shift(s, int(k)), "decode": lambda s, k=3: shift(s, -int(k)),
            "rot13": lambda s: shift(s, 13), "atbash": lambda s: "".join(chr(155 - ord(c)) if c.isupper() else chr(219 - ord(c)) if c.islower() else c for c in s)}

def _soundex(i):
    def code(w):
        w = re.sub(r"[^A-Z]", "", w.upper())
        if not w: return ""
        mapping = str.maketrans("BFPVCGJKQSXZDTLMNR", "111122222222334556")
        digits = re.sub(r"0", "", w[1:].translate(mapping).translate(str.maketrans("", "", "AEIOUHWY")))
        digits = re.sub(r"(.)\1+", r"\1", digits)
        return (w[0] + digits + "000")[:4]
    return {"code": code, "sounds_like": lambda a, b: code(a) == code(b)}

for _n, _d, _f in [
    ("text", "Reverse, count, clean and inspect strings", _text),
    ("slug", "URL slugs: make, validate, title-case, de-duplicate", _slug),
    ("case", "snake/kebab/camel/Pascal/CONSTANT case conversion", _case),
    ("words", "Word splitting, frequencies, longest and initials", _words),
    ("sentences", "Sentence splitting, counting and averages", _sentences),
    ("edit_distance", "Levenshtein, similarity, closest match and anagrams", _edit_distance),
    ("readability", "Syllables, Flesch ease, grade level and reading time", _readability),
    ("wrap", "Text wrapping, indenting, truncating and padding", _wrap),
    ("pluralize", "English plurals, singulars, ordinals and articles", _pluralize),
    ("morse", "Morse code encode/decode", _morse),
    ("nato", "NATO phonetic alphabet spelling", _nato),
    ("roman", "Roman numeral conversion and validation", _roman),
    ("number_words", "Numbers (and money) spelled out in English words", _number_words),
    ("caesar", "Caesar cipher, ROT13 and Atbash", _caesar),
    ("soundex", "Soundex phonetic codes and sounds-like comparison", _soundex),
]:
    _reg(_n, "Text", _d, True, _f)

# ---------------------------------------------------------------- data ----
def _lists(i):
    return {
        "chunk": lambda xs, n: [xs[k:k+int(n)] for k in range(0, len(xs), int(n))],
        "flatten": lambda xs: [y for x in xs for y in (x if isinstance(x, list) else [x])],
        "deep_flatten": lambda xs: _deep_flatten(xs),
        "unique": lambda xs: list(dict.fromkeys(xs)),
        "duplicates": lambda xs: sorted({x for x in xs if xs.count(x) > 1}, key=str),
        "compact": lambda xs: [x for x in xs if truthy(x)],
        "partition": lambda xs, fn: [[x for x in xs if truthy(_call(i, fn, [x]))], [x for x in xs if not truthy(_call(i, fn, [x]))]],
        "group_by": lambda xs, fn: _group_by(i, xs, fn),
        "count_by": lambda xs, fn: {k: len(v) for k, v in _group_by(i, xs, fn).items()},
        "zip": lambda a, b: [[x, y] for x, y in zip(a, b)],
        "unzip": lambda pairs: [[p[0] for p in pairs], [p[1] for p in pairs]],
        "window": lambda xs, n: [xs[k:k+int(n)] for k in range(len(xs) - int(n) + 1)],
        "rotate": lambda xs, n=1: xs[int(n) % len(xs):] + xs[:int(n) % len(xs)] if xs else [],
        "take": lambda xs, n: xs[:int(n)], "drop": lambda xs, n: xs[int(n):],
        "last": lambda xs, n=1: xs[-int(n):] if n != 1 else (xs[-1] if xs else None),
        "first": lambda xs, n=1: xs[:int(n)] if n != 1 else (xs[0] if xs else None),
        "sum_by": lambda xs, fn: sum(_call(i, fn, [x]) for x in xs),
        "max_by": lambda xs, fn: max(xs, key=lambda x: _call(i, fn, [x])),
        "min_by": lambda xs, fn: min(xs, key=lambda x: _call(i, fn, [x])),
        "sort_by": lambda xs, fn: sorted(xs, key=lambda x: _call(i, fn, [x])),
        "intersection": lambda a, b: [x for x in a if x in b],
        "difference": lambda a, b: [x for x in a if x not in b],
        "union": lambda a, b: list(dict.fromkeys(list(a) + list(b))),
        "range_list": lambda a, b, step=1: list(range(int(a), int(b), int(step))),
    }
def _deep_flatten(xs):
    out = []
    for x in xs:
        out.extend(_deep_flatten(x) if isinstance(x, list) else [x])
    return out
def _group_by(i, xs, fn):
    out = {}
    for x in xs: out.setdefault(stringify(_call(i, fn, [x])), []).append(x)
    return out

def _dicts(i):
    return {
        "pick": lambda d, keys: {k: d[k] for k in keys if k in d},
        "omit": lambda d, keys: {k: v for k, v in d.items() if k not in keys},
        "merge": lambda a, b: {**a, **b},
        "invert": lambda d: {stringify(v): k for k, v in d.items()},
        "map_values": lambda d, fn: {k: _call(i, fn, [v]) for k, v in d.items()},
        "map_keys": lambda d, fn: {stringify(_call(i, fn, [k])): v for k, v in d.items()},
        "filter": lambda d, fn: {k: v for k, v in d.items() if truthy(_call(i, fn, [v]))},
        "from_pairs": lambda pairs: {p[0]: p[1] for p in pairs},
        "to_pairs": lambda d: [[k, v] for k, v in d.items()],
        "get_path": lambda d, path, default=None: _get_path(d, path, default),
        "flatten": lambda d, sep=".": _flatten_dict(d, "", sep),
        "defaults": lambda d, defaults: {**defaults, **d},
        "sum_values": lambda d: sum(v for v in d.values() if isinstance(v, (int, float))),
    }
def _get_path(d, path, default=None):
    cur = d
    for part in str(path).split("."):
        if isinstance(cur, dict) and part in cur: cur = cur[part]
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur): cur = cur[int(part)]
        else: return default
    return cur
def _flatten_dict(d, prefix, sep):
    out = {}
    for k, v in d.items():
        key = f"{prefix}{sep}{k}" if prefix else str(k)
        if isinstance(v, dict): out.update(_flatten_dict(v, key, sep))
        else: out[key] = v
    return out

def _sets(i):
    return {
        "from_list": lambda xs: sorted(set(xs), key=str),
        "union": lambda a, b: sorted(set(a) | set(b), key=str),
        "intersection": lambda a, b: sorted(set(a) & set(b), key=str),
        "difference": lambda a, b: sorted(set(a) - set(b), key=str),
        "symmetric_difference": lambda a, b: sorted(set(a) ^ set(b), key=str),
        "is_subset": lambda a, b: set(a) <= set(b),
        "is_superset": lambda a, b: set(a) >= set(b),
        "is_disjoint": lambda a, b: set(a).isdisjoint(b),
        "jaccard": lambda a, b: len(set(a) & set(b)) / len(set(a) | set(b)) if set(a) | set(b) else 1,
    }

def _stack(i):
    return {
        "new": lambda: [],
        "push": lambda s, v: (s.append(v), s)[1],
        "pop": lambda s: s.pop() if s else None,
        "peek": lambda s: s[-1] if s else None,
        "is_empty": lambda s: len(s) == 0,
        "size": lambda s: len(s),
        "clear": lambda s: (s.clear(), s)[1],
    }

def _queue(i):
    return {
        "new": lambda: [],
        "enqueue": lambda q, v: (q.append(v), q)[1],
        "dequeue": lambda q: q.pop(0) if q else None,
        "front": lambda q: q[0] if q else None,
        "is_empty": lambda q: len(q) == 0,
        "size": lambda q: len(q),
        "priority_enqueue": lambda q, v, p: (q.append([p, v]), q.sort(key=lambda x: x[0]), q)[2],
        "priority_dequeue": lambda q: q.pop(0)[1] if q else None,
    }

def _heap(i):
    import heapq
    return {
        "new": lambda: [],
        "push": lambda h, v: (heapq.heappush(h, v), h)[1],
        "pop": lambda h: heapq.heapop(h) if h else None,
        "peek": lambda h: h[0] if h else None,
        "heapify": lambda xs: (heapq.heapify(xs), xs)[1],
        "smallest": lambda xs, n: heapq.nsmallest(int(n), xs),
        "largest": lambda xs, n: heapq.nlargest(int(n), xs),
        "merge_sorted": lambda lists: list(heapq.merge(*lists)),
    }

def _counter(i):
    return {
        "count": lambda xs: _freq([stringify(x) for x in xs]),
        "most_common": lambda xs, n=5: sorted(_freq([stringify(x) for x in xs]).items(), key=lambda kv: -kv[1])[:int(n)],
        "least_common": lambda xs, n=5: sorted(_freq([stringify(x) for x in xs]).items(), key=lambda kv: kv[1])[:int(n)],
        "total": lambda xs: len(xs),
        "unique_count": lambda xs: len(set(map(stringify, xs))),
        "percentages": lambda xs: {k: v / len(xs) * 100 for k, v in _freq([stringify(x) for x in xs]).items()} if xs else {},
    }

def _table(i):
    return {
        "from_rows": lambda headers, rows: [dict(zip(headers, r)) for r in rows],
        "column": lambda rows, key: [r.get(key) for r in rows],
        "sum_column": lambda rows, key: sum(r.get(key, 0) for r in rows),
        "filter": lambda rows, key, value: [r for r in rows if r.get(key) == value],
        "sort_by": lambda rows, key, reverse=False: sorted(rows, key=lambda r: r.get(key), reverse=bool(reverse)),
        "group_by": lambda rows, key: _group_by(i, rows, lambda r: r.get(key)) if False else _table_group(rows, key),
        "pivot_sum": lambda rows, group_key, value_key: {k: sum(r.get(value_key, 0) for r in v) for k, v in _table_group(rows, group_key).items()},
        "headers": lambda rows: sorted({k for r in rows for k in r}),
        "to_markdown": _table_markdown,
    }
def _table_group(rows, key):
    out = {}
    for r in rows: out.setdefault(stringify(r.get(key)), []).append(r)
    return out
def _table_markdown(rows):
    if not rows: return ""
    headers = list(rows[0].keys())
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    lines += ["| " + " | ".join(stringify(r.get(h, "")) for h in headers) + " |" for r in rows]
    return "\n".join(lines)

def _graph(i):
    def bfs(g, start):
        seen, order, q = {start}, [], [start]
        while q:
            node = q.pop(0); order.append(node)
            for nb in g.get(node, []):
                if nb not in seen: seen.add(nb); q.append(nb)
        return order
    def dfs(g, start, seen=None, order=None):
        seen = seen if seen is not None else set(); order = order if order is not None else []
        if start in seen: return order
        seen.add(start); order.append(start)
        for nb in g.get(start, []): dfs(g, nb, seen, order)
        return order
    def shortest(g, start, goal):
        prev, q = {start: None}, [start]
        while q:
            node = q.pop(0)
            if node == goal: break
            for nb in g.get(node, []):
                if nb not in prev: prev[nb] = node; q.append(nb)
        if goal not in prev: return []
        path, cur = [], goal
        while cur is not None: path.append(cur); cur = prev[cur]
        return path[::-1]
    return {
        "bfs": bfs, "dfs": dfs, "shortest_path": shortest,
        "nodes": lambda g: sorted(set(g) | {n for v in g.values() for n in v}, key=str),
        "edges": lambda g: [[a, b] for a, bs in g.items() for b in bs],
        "degree": lambda g, node: len(g.get(node, [])),
        "is_connected": lambda g: len(bfs(g, next(iter(g)))) == len(set(g) | {n for v in g.values() for n in v}) if g else True,
        "reverse": lambda g: _reverse_graph(g),
    }
def _reverse_graph(g):
    out = {}
    for a, bs in g.items():
        out.setdefault(a, [])
        for b in bs: out.setdefault(b, []).append(a)
    return out

def _tree(i):
    def walk(node, depth=0):
        out = [[depth, node.get("value")]]
        for child in node.get("children", []): out += walk(child, depth + 1)
        return out
    def find(node, value):
        if node.get("value") == value: return node
        for child in node.get("children", []):
            hit = find(child, value)
            if hit: return hit
        return None
    return {
        "node": lambda value, children=None: {"value": value, "children": children or []},
        "walk": walk, "find": find,
        "depth": lambda node: 1 + max([_tree_depth(c) for c in node.get("children", [])], default=0),
        "count": lambda node: 1 + sum(_tree_count(c) for c in node.get("children", [])),
        "leaves": lambda node: [node.get("value")] if not node.get("children") else [x for c in node["children"] for x in _tree_leaves(c)],
        "values": lambda node: [v for _, v in walk(node)],
    }
def _tree_depth(n): return 1 + max([_tree_depth(c) for c in n.get("children", [])], default=0)
def _tree_count(n): return 1 + sum(_tree_count(c) for c in n.get("children", []))
def _tree_leaves(n): return [n.get("value")] if not n.get("children") else [x for c in n["children"] for x in _tree_leaves(c)]

def _cache(i):
    def get(c, key, default=None):
        if key not in c["data"]: return default
        c["order"].remove(key); c["order"].append(key)
        return c["data"][key]
    def put(c, key, value):
        if key in c["data"]: c["order"].remove(key)
        c["data"][key] = value; c["order"].append(key)
        while len(c["order"]) > c["capacity"]:
            c["data"].pop(c["order"].pop(0), None)
        return value
    return {
        "new": lambda capacity=128: {"capacity": int(capacity), "data": {}, "order": []},
        "get": get, "put": put,
        "has": lambda c, k: k in c["data"],
        "remove": lambda c, k: (c["data"].pop(k, None), c["order"].remove(k) if k in c["order"] else None, True)[2],
        "clear": lambda c: (c["data"].clear(), c["order"].clear(), c)[2],
        "size": lambda c: len(c["data"]),
        "keys": lambda c: list(c["order"]),
    }

def _trie(i):
    def insert(t, word):
        node = t
        for ch in word: node = node.setdefault(ch, {})
        node["$"] = True
        return t
    def search(t, word, prefix=False):
        node = t
        for ch in word:
            if ch not in node: return False
            node = node[ch]
        return True if prefix else bool(node.get("$"))
    def completions(t, prefix):
        node = t
        for ch in prefix:
            if ch not in node: return []
            node = node[ch]
        out = []
        def rec(n, acc):
            if n.get("$"): out.append(prefix + acc)
            for k in sorted(n):
                if k != "$": rec(n[k], acc + k)
        rec(node, "")
        return out
    return {"new": lambda: {}, "insert": insert, "search": search,
            "has_prefix": lambda t, p: search(t, p, True), "completions": completions,
            "from_words": lambda words: _trie_from(words, insert)}
def _trie_from(words, insert):
    t = {}
    for w in words: insert(t, w)
    return t

def _sorting(i):
    return {
        "bubble": lambda xs: _bubble(list(xs)),
        "insertion": lambda xs: _insertion(list(xs)),
        "selection": lambda xs: _selection(list(xs)),
        "quick": lambda xs: _quick(list(xs)),
        "merge": lambda xs: _merge_sort(list(xs)),
        "is_sorted": lambda xs: list(xs) == sorted(xs),
        "sort_by": lambda xs, fn: sorted(xs, key=lambda x: _call(i, fn, [x])),
        "natural": lambda xs: sorted(xs, key=lambda s: [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", str(s))]),
    }
def _bubble(xs):
    for a in range(len(xs)):
        for b in range(len(xs) - a - 1):
            if xs[b] > xs[b + 1]: xs[b], xs[b + 1] = xs[b + 1], xs[b]
    return xs
def _insertion(xs):
    for a in range(1, len(xs)):
        while a and xs[a - 1] > xs[a]: xs[a - 1], xs[a] = xs[a], xs[a - 1]; a -= 1
    return xs
def _selection(xs):
    for a in range(len(xs)):
        m = min(range(a, len(xs)), key=lambda k: xs[k]); xs[a], xs[m] = xs[m], xs[a]
    return xs
def _quick(xs):
    return xs if len(xs) < 2 else _quick([x for x in xs[1:] if x <= xs[0]]) + [xs[0]] + _quick([x for x in xs[1:] if x > xs[0]])
def _merge_sort(xs):
    if len(xs) < 2: return xs
    mid = len(xs) // 2; a, b = _merge_sort(xs[:mid]), _merge_sort(xs[mid:]); out = []
    while a and b: out.append(a.pop(0) if a[0] <= b[0] else b.pop(0))
    return out + a + b

def _searching(i):
    import bisect
    return {
        "linear": lambda xs, v: xs.index(v) if v in xs else -1,
        "binary": lambda xs, v: (lambda p: p if p < len(xs) and xs[p] == v else -1)(bisect.bisect_left(xs, v)),
        "insertion_point": lambda xs, v: bisect.bisect_left(xs, v),
        "find_all": lambda xs, v: [k for k, x in enumerate(xs) if x == v],
        "find_if": lambda xs, fn: next((x for x in xs if truthy(_call(i, fn, [x]))), None),
        "count_if": lambda xs, fn: sum(1 for x in xs if truthy(_call(i, fn, [x]))),
        "any": lambda xs, fn: any(truthy(_call(i, fn, [x])) for x in xs),
        "all": lambda xs, fn: all(truthy(_call(i, fn, [x])) for x in xs),
    }

for _n, _d, _f in [
    ("lists", "Chunk, flatten, group, partition and transform lists", _lists),
    ("dicts", "Pick/omit/merge/invert maps and dotted-path access", _dicts),
    ("sets", "Set union/intersection/difference and Jaccard similarity", _sets),
    ("stack", "LIFO stack on a list", _stack),
    ("queue", "FIFO and priority queues on a list", _queue),
    ("heap", "Min-heap push/pop and smallest/largest selection", _heap),
    ("counter", "Frequency counting, most/least common and percentages", _counter),
    ("table", "Row tables: columns, filter, group, pivot, Markdown export", _table),
    ("graph", "BFS/DFS traversal and shortest path on adjacency maps", _graph),
    ("tree", "Tree nodes: walk, find, depth, leaves and values", _tree),
    ("cache", "LRU cache with capacity eviction", _cache),
    ("trie", "Prefix trie: insert, search and completions", _trie),
    ("sorting", "Bubble/insertion/selection/quick/merge and natural sort", _sorting),
    ("searching", "Linear/binary search and predicate find/count", _searching),
]:
    _reg(_n, "Data structures", _d, True, _f)

# ------------------------------------------------------------- encoding ----
def _encoding(i):
    b = lambda v: v if isinstance(v, bytes) else stringify(v).encode()
    return {
        "base64_encode": lambda v: base64.b64encode(b(v)).decode(),
        "base64_decode": lambda s: base64.b64decode(s),
        "base64_url_encode": lambda v: base64.urlsafe_b64encode(b(v)).decode().rstrip("="),
        "base64_url_decode": lambda s: base64.urlsafe_b64decode(s + "=" * (-len(s) % 4)),
        "base32_encode": lambda v: base64.b32encode(b(v)).decode(),
        "base32_decode": lambda s: base64.b32decode(s),
        "base16_encode": lambda v: base64.b16encode(b(v)).decode(),
        "hex_encode": lambda v: b(v).hex(),
        "hex_decode": lambda s: bytes.fromhex(s),
        "binary_encode": lambda v: " ".join(f"{c:08b}" for c in b(v)),
        "binary_decode": lambda s: bytes(int(p, 2) for p in s.split()),
        "utf8_encode": lambda s: s.encode(),
        "utf8_decode": lambda v: b(v).decode("utf-8", "replace"),
    }

def _bits(i):
    return {
        "and": lambda a, b: int(a) & int(b), "or": lambda a, b: int(a) | int(b),
        "xor": lambda a, b: int(a) ^ int(b), "not": lambda a: ~int(a),
        "shift_left": lambda a, n: int(a) << int(n), "shift_right": lambda a, n: int(a) >> int(n),
        "count_ones": lambda a: bin(int(a)).count("1"),
        "is_power_of_two": lambda a: a > 0 and (int(a) & (int(a) - 1)) == 0,
        "to_binary": lambda a: bin(int(a))[2:],
        "from_binary": lambda s: int(s, 2),
        "to_octal": lambda a: oct(int(a))[2:], "from_octal": lambda s: int(s, 8),
        "to_hex": lambda a: hex(int(a))[2:], "from_hex": lambda s: int(s, 16),
        "rotate_left": lambda a, n, bits=32: ((int(a) << int(n)) | (int(a) >> (bits - int(n)))) & ((1 << bits) - 1),
    }

def _checksum(i):
    b = lambda v: v if isinstance(v, bytes) else stringify(v).encode()
    return {
        "crc32": lambda v: zlib.crc32(b(v)) & 0xffffffff,
        "adler32": lambda v: zlib.adler32(b(v)) & 0xffffffff,
        "sum_bytes": lambda v: sum(b(v)) % 256,
        "luhn_valid": _luhn_valid,
        "luhn_check_digit": lambda s: (10 - _luhn_sum(s + "0") % 10) % 10,
        "isbn13_valid": _isbn13_valid,
        "isbn10_valid": _isbn10_valid,
        "ean13_valid": lambda s: len(re.sub(r"\D", "", s)) == 13 and _luhn_valid(re.sub(r"\D", "", s)[::-1]) if False else _ean13_valid(s),
    }
def _luhn_sum(s):
    digits = [int(c) for c in re.sub(r"\D", "", str(s))]
    total = 0
    for idx, d in enumerate(reversed(digits)):
        if idx % 2 == 1:
            d *= 2
            if d > 9: d -= 9
        total += d
    return total
def _luhn_valid(s): return _luhn_sum(s) % 10 == 0 and len(re.sub(r"\D", "", str(s))) >= 2
def _isbn13_valid(s):
    d = re.sub(r"\D", "", str(s))
    return len(d) == 13 and sum(int(c) * (1 if k % 2 == 0 else 3) for k, c in enumerate(d)) % 10 == 0
def _isbn10_valid(s):
    d = re.sub(r"[^0-9Xx]", "", str(s)).upper()
    return len(d) == 10 and sum((10 if c == "X" else int(c)) * (10 - k) for k, c in enumerate(d)) % 11 == 0
def _ean13_valid(s):
    d = re.sub(r"\D", "", str(s))
    return len(d) == 13 and sum(int(c) * (1 if k % 2 == 0 else 3) for k, c in enumerate(d)) % 10 == 0

def _uuids(i):
    return {
        "new": lambda: str(uuid.uuid4()),
        "is_valid": lambda s: _try_uuid(s),
        "version": lambda s: uuid.UUID(str(s)).version,
        "namespace_dns": lambda name: str(uuid.uuid5(uuid.NAMESPACE_DNS, str(name))),
        "namespace_url": lambda name: str(uuid.uuid5(uuid.NAMESPACE_URL, str(name))),
        "short": lambda: base64.urlsafe_b64encode(uuid.uuid4().bytes).decode().rstrip("="),
        "nil": lambda: str(uuid.UUID(int=0)),
    }
def _try_uuid(s):
    try: uuid.UUID(str(s)); return True
    except Exception: return False

def _semver(i):
    parse = lambda s: [int(x) for x in re.findall(r"\d+", str(s).split("-")[0])[:3]] + [0] * (3 - len(re.findall(r"\d+", str(s).split("-")[0])[:3]))
    return {
        "parse": lambda s: {"major": parse(s)[0], "minor": parse(s)[1], "patch": parse(s)[2]},
        "compare": lambda a, b: (parse(a) > parse(b)) - (parse(a) < parse(b)),
        "is_valid": lambda s: bool(re.fullmatch(r"\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?", str(s))),
        "bump_major": lambda s: f"{parse(s)[0]+1}.0.0",
        "bump_minor": lambda s: f"{parse(s)[0]}.{parse(s)[1]+1}.0",
        "bump_patch": lambda s: f"{parse(s)[0]}.{parse(s)[1]}.{parse(s)[2]+1}",
        "satisfies_caret": lambda s, base: parse(s)[0] == parse(base)[0] and parse(s) >= parse(base),
        "satisfies_tilde": lambda s, base: parse(s)[:2] == parse(base)[:2] and parse(s) >= parse(base),
        "sort": lambda versions: sorted(versions, key=parse),
    }

def _ini(i):
    def parse(text):
        out, section = {}, "default"
        out[section] = {}
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith((";", "#")): continue
            if line.startswith("[") and line.endswith("]"):
                section = line[1:-1].strip(); out.setdefault(section, {})
            elif "=" in line or ":" in line:
                k, v = re.split(r"[=:]", line, 1); out[section][k.strip()] = v.strip()
        return {k: v for k, v in out.items() if v or k != "default"}
    def stringify_ini(d):
        lines = []
        for section, values in d.items():
            lines.append(f"[{section}]")
            lines += [f"{k} = {v}" for k, v in values.items()]
        return "\n".join(lines)
    return {"parse": parse, "stringify": stringify_ini}

def _envfile(i):
    def parse(text):
        out = {}
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line: continue
            if line.startswith("export "): line = line[7:]
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip("\"'")
        return out
    return {"parse": parse,
            "stringify": lambda d: "\n".join(f"{k}={v}" for k, v in d.items()),
            "mask": lambda d: {k: ("***" if re.search(r"key|secret|token|password", k, re.I) else v) for k, v in d.items()}}

def _yaml_lite(i):
    """Flat + one-level nested YAML subset (key: value, lists with -)."""
    def parse(text):
        out, current, list_key = {}, None, None
        for raw in text.splitlines():
            if not raw.strip() or raw.strip().startswith("#"): continue
            indent = len(raw) - len(raw.lstrip())
            line = raw.strip()
            if line.startswith("- "):
                if list_key:
                    target = out if current is None else out[current]
                    target.setdefault(list_key, []).append(_yaml_scalar(line[2:]))
                continue
            if ":" not in line: continue
            k, v = line.split(":", 1); k, v = k.strip(), v.strip()
            if indent == 0:
                if v == "": current, list_key = k, None; out[k] = {}
                else: current, list_key = None, k; out[k] = _yaml_scalar(v)
            else:
                target = out.setdefault(current, {}) if current else out
                if v == "": list_key = k; target[k] = []
                else: list_key = k; target[k] = _yaml_scalar(v)
        return out
    def dump(d):
        lines = []
        for k, v in d.items():
            if isinstance(v, dict):
                lines.append(f"{k}:")
                lines += [f"  {kk}: {vv}" for kk, vv in v.items()]
            elif isinstance(v, list):
                lines.append(f"{k}:")
                lines += [f"  - {item}" for item in v]
            else: lines.append(f"{k}: {v}")
        return "\n".join(lines)
    return {"parse": parse, "stringify": dump}
def _yaml_scalar(v):
    if v in ("true", "True"): return True
    if v in ("false", "False"): return False
    if v in ("null", "~", ""): return None
    try: return int(v)
    except ValueError: pass
    try: return float(v)
    except ValueError: return v.strip("\"'")

def _xml_lite(i):
    import xml.etree.ElementTree as ET
    def parse(text):
        root = ET.fromstring(text)
        def conv(el):
            out = dict(el.attrib)
            for child in el:
                val = conv(child)
                if child.tag in out:
                    if not isinstance(out[child.tag], list): out[child.tag] = [out[child.tag]]
                    out[child.tag].append(val)
                else: out[child.tag] = val
            text_ = (el.text or "").strip()
            if text_ and not out: return text_
            if text_: out["#text"] = text_
            return out
        return {root.tag: conv(root)}
    return {
        "parse": parse,
        "escape": lambda s: _html.escape(str(s), quote=True),
        "unescape": lambda s: _html.unescape(str(s)),
        "tag": lambda name, content, attrs=None: f"<{name}{''.join(f' {k}=\"{_html.escape(str(v), quote=True)}\"' for k, v in (attrs or {}).items())}>{content}</{name}>",
        "strip_tags": lambda s: re.sub(r"<[^>]+>", "", str(s)),
    }

def _markdown(i):
    return {
        "heading": lambda text, level=1: "#" * int(level) + " " + str(text),
        "bold": lambda s: f"**{s}**", "italic": lambda s: f"*{s}*",
        "code": lambda s: f"`{s}`",
        "code_block": lambda s, lang="": f"```{lang}\n{s}\n```",
        "link": lambda text, url: f"[{text}]({url})",
        "image": lambda alt, url: f"![{alt}]({url})",
        "list": lambda items: "\n".join(f"- {x}" for x in items),
        "ordered_list": lambda items: "\n".join(f"{k+1}. {x}" for k, x in enumerate(items)),
        "quote": lambda s: "\n".join("> " + line for line in str(s).splitlines()),
        "table": _table_markdown,
        "strip": lambda s: re.sub(r"[*_`#>\[\]()]", "", str(s)),
        "headings": lambda s: [[len(m.group(1)), m.group(2)] for m in re.finditer(r"^(#{1,6})\s+(.+)$", s, re.M)],
    }

def _json_tools(i):
    return {
        "parse": lambda s: _json.loads(s),
        "stringify": lambda v, indent=None: _json.dumps(v, indent=indent, default=stringify, sort_keys=True),
        "pretty": lambda v: _json.dumps(v, indent=2, default=stringify, sort_keys=True),
        "is_valid": lambda s: _is_json(s),
        "get_path": lambda v, path, default=None: _get_path(v if isinstance(v, (dict, list)) else _json.loads(v), path, default),
        "keys_deep": lambda v: sorted(_deep_keys(v)),
        "flatten": lambda v: _flatten_dict(v, "", ".") if isinstance(v, dict) else v,
        "size_bytes": lambda v: len(_json.dumps(v, default=stringify).encode()),
    }
def _is_json(s):
    try: _json.loads(s); return True
    except Exception: return False
def _deep_keys(v, prefix=""):
    out = []
    if isinstance(v, dict):
        for k, val in v.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            out.append(key); out += _deep_keys(val, key)
    return out

def _jsonpath(i):
    return {
        "get": lambda v, path, default=None: _get_path(v, re.sub(r"^\$\.?", "", str(path)).replace("[", ".").replace("]", ""), default),
        "has": lambda v, path: _get_path(v, re.sub(r"^\$\.?", "", str(path)), None) is not None,
        "paths": lambda v: _deep_keys(v),
    }

def _compression(i):
    import bz2, gzip, lzma
    b = lambda v: v if isinstance(v, bytes) else stringify(v).encode()
    return {
        "zlib_compress": lambda v: zlib.compress(b(v)),
        "zlib_decompress": lambda v: zlib.decompress(b(v)),
        "gzip_compress": lambda v: gzip.compress(b(v)),
        "gzip_decompress": lambda v: gzip.decompress(b(v)),
        "bz2_compress": lambda v: bz2.compress(b(v)),
        "bz2_decompress": lambda v: bz2.decompress(b(v)),
        "lzma_compress": lambda v: lzma.compress(b(v)),
        "lzma_decompress": lambda v: lzma.decompress(b(v)),
        "ratio": lambda v: len(zlib.compress(b(v))) / max(1, len(b(v))),
    }

for _n, _d, _f in [
    ("encoding", "Base64/32/16, hex, binary and UTF-8 encode/decode", _encoding),
    ("bits", "Bitwise ops, shifts, binary/octal/hex number conversion", _bits),
    ("checksum", "CRC32, Adler32, Luhn, ISBN and EAN-13 validation", _checksum),
    ("uuids", "UUID generation, validation and deterministic namespace UUIDs", _uuids),
    ("semver", "Semantic version parse, compare, bump and range checks", _semver),
    ("ini", "INI config file parse and stringify", _ini),
    ("envfile", ".env file parse, stringify and secret masking", _envfile),
    ("yaml_lite", "YAML subset (flat + one nested level, lists) parse/dump", _yaml_lite),
    ("xml_lite", "XML parse to maps, escaping, tag building, tag stripping", _xml_lite),
    ("markdown", "Build Markdown: headings, lists, links, tables, code", _markdown),
    ("json_tools", "JSON parse/pretty/path access/deep keys/flatten", _json_tools),
    ("jsonpath", "Dotted/bracket path lookup into nested data", _jsonpath),
    ("compression", "zlib/gzip/bz2/lzma compress and decompress", _compression),
]:
    _reg(_n, "Encoding & formats", _d, True, _f)

# ------------------------------------------------------------- datetime ----
def _dates(i):
    parse = lambda s: datetime.fromisoformat(str(s).replace("Z", "+00:00")).date() if "T" in str(s) else date.fromisoformat(str(s))
    return {
        "today": lambda: date.today().isoformat(),
        "parse": lambda s: parse(s).isoformat(),
        "add_days": lambda s, n: (parse(s) + timedelta(days=int(n))).isoformat(),
        "diff_days": lambda a, b: (parse(b) - parse(a)).days,
        "weekday": lambda s: parse(s).strftime("%A"),
        "weekday_number": lambda s: parse(s).isoweekday(),
        "is_weekend": lambda s: parse(s).isoweekday() >= 6,
        "format": lambda s, fmt="%d %B %Y": parse(s).strftime(fmt),
        "month_name": lambda s: parse(s).strftime("%B"),
        "days_in_month": lambda y, m: _cal.monthrange(int(y), int(m))[1],
        "is_leap_year": lambda y: _cal.isleap(int(y)),
        "day_of_year": lambda s: parse(s).timetuple().tm_yday,
        "age_years": lambda birth, on=None: _age(parse(birth), parse(on) if on else date.today()),
        "next_weekday": lambda s, weekday: _next_weekday(parse(s), int(weekday)),
    }
def _age(birth, on):
    return on.year - birth.year - ((on.month, on.day) < (birth.month, birth.day))
def _next_weekday(d, weekday):
    delta = (weekday - d.isoweekday()) % 7 or 7
    return (d + timedelta(days=delta)).isoformat()

def _calendarx(i):
    return {
        "month_calendar": lambda y, m: _cal.monthcalendar(int(y), int(m)),
        "month_name": lambda m: _cal.month_name[int(m)],
        "day_name": lambda d: _cal.day_name[int(d) % 7],
        "weeks_in_year": lambda y: date(int(y), 12, 28).isocalendar()[1],
        "iso_week": lambda s: list(date.fromisoformat(str(s)).isocalendar()),
        "quarter": lambda s: (date.fromisoformat(str(s)).month - 1) // 3 + 1,
        "first_of_month": lambda s: date.fromisoformat(str(s)).replace(day=1).isoformat(),
        "last_of_month": lambda s: (lambda d: d.replace(day=_cal.monthrange(d.year, d.month)[1]).isoformat())(date.fromisoformat(str(s))),
    }

def _durations(i):
    return {
        "to_seconds": lambda h=0, m=0, s=0, d=0: d * 86400 + h * 3600 + m * 60 + s,
        "human": _seconds_human,
        "parse": _parse_duration,
        "between": lambda a, b: abs((datetime.fromisoformat(str(b)) - datetime.fromisoformat(str(a))).total_seconds()),
        "add_to_time": lambda hhmm, minutes: _add_minutes(hhmm, int(minutes)),
        "minutes_between": lambda a, b: (_hhmm(b) - _hhmm(a)) % 1440,
    }
def _parse_duration(s):
    total = 0
    for value, unit in re.findall(r"(\d+(?:\.\d+)?)\s*([dhms])", str(s).lower()):
        total += float(value) * {"d": 86400, "h": 3600, "m": 60, "s": 1}[unit]
    return total
def _hhmm(s):
    h, m = str(s).split(":")[:2]; return int(h) * 60 + int(m)
def _add_minutes(hhmm, minutes):
    total = (_hhmm(hhmm) + minutes) % 1440
    return f"{total // 60:02d}:{total % 60:02d}"

def _timestamps(i):
    return {
        "now": lambda: time.time(),
        "now_ms": lambda: int(time.time() * 1000),
        "to_iso": lambda ts: datetime.fromtimestamp(float(ts), timezone.utc).isoformat(),
        "from_iso": lambda s: datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp(),
        "to_date": lambda ts: datetime.fromtimestamp(float(ts), timezone.utc).date().isoformat(),
        "relative": _relative_time,
    }
def _relative_time(ts, now=None):
    diff = (now if now is not None else time.time()) - float(ts)
    future = diff < 0; diff = abs(diff)
    for secs, name in [(31536000, "year"), (2592000, "month"), (604800, "week"), (86400, "day"), (3600, "hour"), (60, "minute")]:
        if diff >= secs:
            n = int(diff // secs)
            return f"in {n} {name}{'s' if n != 1 else ''}" if future else f"{n} {name}{'s' if n != 1 else ''} ago"
    return "just now"

def _business_days(i):
    def add(start, n):
        d, step, left = date.fromisoformat(str(start)), 1 if n >= 0 else -1, abs(int(n))
        while left:
            d += timedelta(days=step)
            if d.isoweekday() < 6: left -= 1
        return d.isoformat()
    def between(a, b):
        a, b = date.fromisoformat(str(a)), date.fromisoformat(str(b))
        if a > b: a, b = b, a
        return sum(1 for k in range((b - a).days + 1) if (a + timedelta(days=k)).isoweekday() < 6)
    return {"add": add, "between": between,
            "is_business_day": lambda s: date.fromisoformat(str(s)).isoweekday() < 6,
            "next_business_day": lambda s: add(s, 1)}

def _cron(i):
    def matches(expr, dt=None):
        dt = dt or datetime.now()
        fields = str(expr).split()
        if len(fields) != 5: raise XvnError("cron: expected 5 fields")
        values = [dt.minute, dt.hour, dt.day, dt.month, dt.isoweekday() % 7]
        return all(_cron_field(f, v) for f, v in zip(fields, values))
    def describe(expr):
        m, h, dom, mon, dow = str(expr).split()
        if expr == "* * * * *": return "every minute"
        if m.startswith("*/"): return f"every {m[2:]} minutes"
        return f"at {h}:{m.zfill(2)}" + (f" on day {dom}" if dom != "*" else "") + (f" in month {mon}" if mon != "*" else "") + (f" on weekday {dow}" if dow != "*" else " daily")
    return {"matches": lambda expr: matches(expr),
            "matches_at": lambda expr, iso: matches(expr, datetime.fromisoformat(str(iso))),
            "is_valid": lambda expr: len(str(expr).split()) == 5 and all(re.fullmatch(r"[\d*/,\-]+", f) for f in str(expr).split()),
            "describe": describe}
def _cron_field(field, value):
    for part in field.split(","):
        if part == "*": return True
        if part.startswith("*/"):
            if value % int(part[2:]) == 0: return True
        elif "-" in part:
            lo, hi = part.split("-")
            if int(lo) <= value <= int(hi): return True
        elif int(part) == value: return True
    return False

def _timezone_tools(i):
    offsets = {"WAT": 1, "GMT": 0, "UTC": 0, "CET": 1, "EET": 2, "EAT": 3, "SAST": 2,
               "EST": -5, "CST": -6, "MST": -7, "PST": -8, "IST": 5.5, "JST": 9, "AEST": 10}
    return {
        "offset_hours": lambda zone: offsets[str(zone).upper()],
        "convert_hour": lambda hour, from_zone, to_zone: (hour - offsets[str(from_zone).upper()] + offsets[str(to_zone).upper()]) % 24,
        "zones": lambda: sorted(offsets),
        "lagos_now": lambda: datetime.now(timezone(timedelta(hours=1))).isoformat(),
        "utc_now": lambda: datetime.now(timezone.utc).isoformat(),
    }

def _countdown(i):
    return {
        "days_until": lambda s: (date.fromisoformat(str(s)) - date.today()).days,
        "between": lambda a, b: (date.fromisoformat(str(b)) - date.fromisoformat(str(a))).days,
        "is_past": lambda s: date.fromisoformat(str(s)) < date.today(),
        "is_today": lambda s: date.fromisoformat(str(s)) == date.today(),
        "human_until": lambda s: _seconds_human(abs((date.fromisoformat(str(s)) - date.today()).days) * 86400),
    }

for _n, _d, _f in [
    ("dates", "Date parse, arithmetic, weekday, age and formatting", _dates),
    ("calendarx", "Month calendars, ISO weeks, quarters and month bounds", _calendarx),
    ("durations", "Duration parsing, humanising and clock arithmetic", _durations),
    ("timestamps", "Unix timestamps, ISO conversion and relative time", _timestamps),
    ("business_days", "Business-day addition and counting (Mon-Fri)", _business_days),
    ("cron", "Cron expression matching, validation and description", _cron),
    ("timezone_tools", "Fixed-offset zone conversion incl. WAT (Lagos)", _timezone_tools),
    ("countdown", "Days until/since a date and past/today checks", _countdown),
]:
    _reg(_n, "Date & time", _d, True, _f)

# ------------------------------------------------------- finance/trading ----
def _finance(i):
    return {
        "simple_interest": lambda p, rate_pct, years: p * rate_pct / 100 * years,
        "compound": lambda p, rate_pct, years, per_year=1: p * (1 + rate_pct / 100 / per_year) ** (per_year * years),
        "future_value": lambda p, rate_pct, years: p * (1 + rate_pct / 100) ** years,
        "present_value": lambda fv, rate_pct, years: fv / (1 + rate_pct / 100) ** years,
        "roi_percent": lambda gain, cost: gain / cost * 100,
        "cagr_percent": lambda start, end, years: ((end / start) ** (1 / years) - 1) * 100,
        "rule_of_72_years": lambda rate_pct: 72 / rate_pct,
        "inflation_adjust": lambda amount, inflation_pct, years: amount / (1 + inflation_pct / 100) ** years,
        "savings_goal_monthly": lambda goal, months, current=0: max(0, goal - current) / months,
        "emergency_fund": lambda monthly_expenses, months=6: monthly_expenses * months,
    }

def _loans(i):
    def payment(principal, annual_rate_pct, months):
        r = annual_rate_pct / 100 / 12
        return principal / months if r == 0 else principal * r / (1 - (1 + r) ** -months)
    def schedule(principal, annual_rate_pct, months):
        r, pay, bal, out = annual_rate_pct / 100 / 12, payment(principal, annual_rate_pct, months), principal, []
        for m in range(1, int(months) + 1):
            interest = bal * r; princ = pay - interest; bal = max(0, bal - princ)
            out.append({"month": m, "payment": round(pay, 2), "interest": round(interest, 2),
                        "principal": round(princ, 2), "balance": round(bal, 2)})
        return out
    return {
        "monthly_payment": payment,
        "total_interest": lambda p, rate, months: payment(p, rate, months) * months - p,
        "total_cost": lambda p, rate, months: payment(p, rate, months) * months,
        "schedule": schedule,
        "payoff_months": lambda balance, annual_rate_pct, monthly: _payoff(balance, annual_rate_pct, monthly),
    }
def _payoff(balance, rate_pct, monthly):
    r, months = rate_pct / 100 / 12, 0
    while balance > 0 and months < 1200:
        balance = balance * (1 + r) - monthly; months += 1
        if monthly <= balance * r and balance > 0 and months > 1: return -1
    return months

def _budgeting(i):
    return {
        "fifty_thirty_twenty": lambda income: {"needs": income * .5, "wants": income * .3, "savings": income * .2},
        "remaining": lambda income, expenses: income - sum(expenses.values() if isinstance(expenses, dict) else expenses),
        "expense_shares": lambda expenses: {k: v / sum(expenses.values()) * 100 for k, v in expenses.items()},
        "daily_allowance": lambda amount, days: amount / days,
        "runway_months": lambda savings, monthly_burn: savings / monthly_burn if monthly_burn else 0,
        "savings_rate_percent": lambda income, saved: saved / income * 100,
    }

def _tax(i):
    def progressive(income, brackets):
        tax, prev = 0, 0
        for limit, rate in brackets:
            taxable = min(income, limit) - prev
            if taxable > 0: tax += taxable * rate / 100
            prev = limit
            if income <= limit: break
        return tax
    return {
        "flat": lambda income, rate_pct: income * rate_pct / 100,
        "progressive": progressive,
        "effective_rate": lambda income, tax_paid: tax_paid / income * 100 if income else 0,
        "vat_add": lambda amount, rate_pct=7.5: amount * (1 + rate_pct / 100),
        "vat_extract": lambda amount, rate_pct=7.5: amount - amount / (1 + rate_pct / 100),
        "vat_amount": lambda amount, rate_pct=7.5: amount * rate_pct / 100,
        "withholding": lambda amount, rate_pct: amount * rate_pct / 100,
    }

def _trading(i):
    return {
        "rr": lambda entry, stop, target: abs(target - entry) / abs(entry - stop),
        "risk_amount": lambda balance, risk_pct: balance * risk_pct / 100,
        "position_units": lambda balance, risk_pct, entry, stop: (balance * risk_pct / 100) / abs(entry - stop),
        "pnl_long": lambda entry, exit_, units: (exit_ - entry) * units,
        "pnl_short": lambda entry, exit_, units: (entry - exit_) * units,
        "percent_move": lambda entry, exit_: (exit_ - entry) / entry * 100,
        "breakeven_winrate": lambda rr: 1 / (1 + rr) * 100,
        "expectancy": lambda winrate_pct, avg_win, avg_loss: winrate_pct / 100 * avg_win - (1 - winrate_pct / 100) * avg_loss,
        "kelly_fraction": lambda winrate_pct, rr: max(0, (winrate_pct / 100 * rr - (1 - winrate_pct / 100)) / rr),
        "drawdown_percent": lambda peak, trough: (peak - trough) / peak * 100,
        "recovery_percent": lambda drawdown_pct: drawdown_pct / (100 - drawdown_pct) * 100,
        "pip_value": lambda lots, pip_size=0.0001, contract=100000: lots * contract * pip_size,
        "spread_cost": lambda spread, units: spread * units,
        "sell_ladder": lambda: [[2, 50], [5, 20], [10, 15], [25, 10], ["moonbag", 5]],
    }

def _indicators(i):
    def sma(xs, n): return [sum(xs[k-int(n)+1:k+1]) / int(n) for k in range(int(n) - 1, len(xs))]
    def ema(xs, n):
        k, out, prev = 2 / (int(n) + 1), [], xs[0]
        for x in xs: prev = x * k + prev * (1 - k); out.append(prev)
        return out
    def rsi(xs, n=14):
        gains, losses = [], []
        for a, b in zip(xs, xs[1:]):
            gains.append(max(0, b - a)); losses.append(max(0, a - b))
        avg_gain = sum(gains[-int(n):]) / int(n); avg_loss = sum(losses[-int(n):]) / int(n)
        return 100 if avg_loss == 0 else 100 - 100 / (1 + avg_gain / avg_loss)
    return {
        "sma": sma, "ema": ema, "rsi": rsi,
        "macd": lambda xs, fast=12, slow=26: ema(xs, fast)[-1] - ema(xs, slow)[-1],
        "bollinger": lambda xs, n=20, mult=2: _bollinger(xs, int(n), mult),
        "atr": lambda highs, lows, closes, n=14: _atr(highs, lows, closes, int(n)),
        "vwap": lambda prices, volumes: sum(p * v for p, v in zip(prices, volumes)) / sum(volumes),
        "momentum": lambda xs, n=10: xs[-1] - xs[-1 - int(n)],
        "roc_percent": lambda xs, n=10: (xs[-1] / xs[-1 - int(n)] - 1) * 100,
        "highest": lambda xs, n=None: max(xs[-int(n):] if n else xs),
        "lowest": lambda xs, n=None: min(xs[-int(n):] if n else xs),
        "engulfing_bullish": lambda prev_open, prev_close, open_, close: prev_close < prev_open and close > open_ and close >= prev_open and open_ <= prev_close,
        "engulfing_bearish": lambda prev_open, prev_close, open_, close: prev_close > prev_open and close < open_ and close <= prev_open and open_ >= prev_close,
    }
def _bollinger(xs, n, mult):
    window = xs[-n:]; mid = sum(window) / len(window)
    sd = _stats.pstdev(_nums(window))
    return {"upper": mid + mult * sd, "middle": mid, "lower": mid - mult * sd}
def _atr(highs, lows, closes, n):
    ranges = [max(h - l, abs(h - pc), abs(l - pc)) for h, l, pc in zip(highs[1:], lows[1:], closes[:-1])]
    return sum(ranges[-n:]) / min(n, len(ranges))

def _risk(i):
    return {
        "value_at_risk": lambda value, volatility_pct, z=1.645: value * volatility_pct / 100 * z,
        "sharpe": lambda returns, risk_free_pct=0: _sharpe(returns, risk_free_pct),
        "max_drawdown": _max_drawdown,
        "win_rate": lambda wins, total: wins / total * 100 if total else 0,
        "profit_factor": lambda gross_profit, gross_loss: gross_profit / gross_loss if gross_loss else 0,
        "average_r": lambda r_multiples: sum(r_multiples) / len(r_multiples) if r_multiples else 0,
        "consecutive_losses_probability": lambda loss_rate_pct, streak: (loss_rate_pct / 100) ** streak,
    }
def _sharpe(returns, risk_free_pct):
    excess = [r - risk_free_pct / len(returns) for r in returns]
    sd = _stats.pstdev(_nums(returns))
    return _stats.fmean(_nums(excess)) / sd if sd else 0
def _max_drawdown(equity):
    peak, worst = equity[0], 0
    for v in equity:
        peak = max(peak, v); worst = max(worst, (peak - v) / peak * 100 if peak else 0)
    return worst

def _portfolio(i):
    return {
        "value": lambda holdings, prices: sum(holdings[k] * prices.get(k, 0) for k in holdings),
        "weights": lambda holdings, prices: {k: holdings[k] * prices.get(k, 0) / sum(holdings[x] * prices.get(x, 0) for x in holdings) * 100 for k in holdings},
        "rebalance_trades": lambda holdings, prices, targets: _rebalance(holdings, prices, targets),
        "dividend_yield": lambda annual_dividend, price: annual_dividend / price * 100,
        "total_return_percent": lambda start, end, income=0: (end - start + income) / start * 100,
    }
def _rebalance(holdings, prices, targets):
    total = sum(holdings[k] * prices.get(k, 0) for k in holdings)
    return {k: round(total * targets.get(k, 0) / 100 / prices[k] - holdings.get(k, 0), 6) for k in targets if prices.get(k)}

def _forex(i):
    return {
        "convert": lambda amount, rate: amount * rate,
        "inverse_rate": lambda rate: 1 / rate,
        "cross_rate": lambda a_usd, b_usd: b_usd / a_usd,
        "pips_between": lambda a, b, pip=0.0001: abs(b - a) / pip,
        "spread_pips": lambda bid, ask, pip=0.0001: (ask - bid) / pip,
        "mid_price": lambda bid, ask: (bid + ask) / 2,
        "lots_to_units": lambda lots: lots * 100000,
        "margin_required": lambda units, price, leverage: units * price / leverage,
    }

def _crypto_math(i):
    return {
        "sats_to_btc": lambda sats: sats / 100_000_000,
        "btc_to_sats": lambda btc: int(btc * 100_000_000),
        "market_cap": lambda price, supply: price * supply,
        "fdv": lambda price, max_supply: price * max_supply,
        "multiple": lambda entry_mcap, current_mcap: current_mcap / entry_mcap,
        "ladder_proceeds": _ladder_proceeds,
        "impermanent_loss_percent": lambda price_ratio: (2 * math.sqrt(price_ratio) / (1 + price_ratio) - 1) * 100,
        "apy_to_apr": lambda apy_pct, compounds=365: compounds * ((1 + apy_pct / 100) ** (1 / compounds) - 1) * 100,
        "apr_to_apy": lambda apr_pct, compounds=365: ((1 + apr_pct / 100 / compounds) ** compounds - 1) * 100,
    }
def _ladder_proceeds(amount=1):
    # 50%@2x, 20%@5x, 15%@10x, 10%@25x, 5% moonbag (valued at 25x here)
    return amount * (0.5 * 2 + 0.2 * 5 + 0.15 * 10 + 0.1 * 25 + 0.05 * 25)

def _naira(i):
    return {
        "format": lambda amount: "₦" + f"{amount:,.0f}",
        "format_kobo": lambda amount: "₦" + f"{amount:,.2f}",
        "to_kobo": lambda naira: int(round(naira * 100)),
        "from_kobo": lambda kobo: kobo / 100,
        "parse": lambda s: float(re.sub(r"[₦,\s]|NGN", "", str(s), flags=re.I)),
        "compact": lambda amount: _compact_money(amount),
        "words": lambda amount: _number_words(i)["money_words"](amount),
    }
def _compact_money(amount):
    for limit, suffix in [(1e12, "tn"), (1e9, "bn"), (1e6, "m"), (1e3, "k")]:
        if abs(amount) >= limit: return f"₦{amount/limit:.1f}{suffix}".replace(".0", "")
    return f"₦{amount:,.0f}"

_NG_STATES = ["Abia","Adamawa","Akwa Ibom","Anambra","Bauchi","Bayelsa","Benue","Borno","Cross River","Delta","Ebonyi","Edo","Ekiti","Enugu","FCT","Gombe","Imo","Jigawa","Kaduna","Kano","Katsina","Kebbi","Kogi","Kwara","Lagos","Nasarawa","Niger","Ogun","Ondo","Osun","Oyo","Plateau","Rivers","Sokoto","Taraba","Yobe","Zamfara"]
_NG_CAPITALS = {"Abia":"Umuahia","Adamawa":"Yola","Akwa Ibom":"Uyo","Anambra":"Awka","Bauchi":"Bauchi","Bayelsa":"Yenagoa","Benue":"Makurdi","Borno":"Maiduguri","Cross River":"Calabar","Delta":"Asaba","Ebonyi":"Abakaliki","Edo":"Benin City","Ekiti":"Ado Ekiti","Enugu":"Enugu","FCT":"Abuja","Gombe":"Gombe","Imo":"Owerri","Jigawa":"Dutse","Kaduna":"Kaduna","Kano":"Kano","Katsina":"Katsina","Kebbi":"Birnin Kebbi","Kogi":"Lokoja","Kwara":"Ilorin","Lagos":"Ikeja","Nasarawa":"Lafia","Niger":"Minna","Ogun":"Abeokuta","Ondo":"Akure","Osun":"Osogbo","Oyo":"Ibadan","Plateau":"Jos","Rivers":"Port Harcourt","Sokoto":"Sokoto","Taraba":"Jalingo","Yobe":"Damaturu","Zamfara":"Gusau"}
def _nigeria(i):
    return {
        "states": lambda: list(_NG_STATES),
        "state_count": lambda: len(_NG_STATES),
        "capital": lambda state: _NG_CAPITALS.get(str(state).title()),
        "capitals": lambda: dict(_NG_CAPITALS),
        "is_state": lambda s: str(s).title() in _NG_STATES,
        "calling_code": lambda: "+234",
        "currency": lambda: "NGN",
        "fixed_holidays": lambda year: [f"{int(year)}-01-01", f"{int(year)}-05-01", f"{int(year)}-06-12",
                                        f"{int(year)}-10-01", f"{int(year)}-12-25", f"{int(year)}-12-26"],
        "geo_zones": lambda: {"North Central": ["Benue","FCT","Kogi","Kwara","Nasarawa","Niger","Plateau"],
                              "North East": ["Adamawa","Bauchi","Borno","Gombe","Taraba","Yobe"],
                              "North West": ["Jigawa","Kaduna","Kano","Katsina","Kebbi","Sokoto","Zamfara"],
                              "South East": ["Abia","Anambra","Ebonyi","Enugu","Imo"],
                              "South South": ["Akwa Ibom","Bayelsa","Cross River","Delta","Edo","Rivers"],
                              "South West": ["Ekiti","Lagos","Ogun","Ondo","Osun","Oyo"]},
    }

def _ng_phone(i):
    def normalize(s):
        d = re.sub(r"\D", "", str(s))
        if d.startswith("234") and len(d) == 13: return "+" + d
        if d.startswith("0") and len(d) == 11: return "+234" + d[1:]
        if len(d) == 10: return "+234" + d
        return None
    return {
        "normalize": normalize,
        "is_valid": lambda s: normalize(s) is not None and normalize(s)[4] in "789",
        "format_local": lambda s: ("0" + normalize(s)[4:]) if normalize(s) else None,
        "mask": lambda s: (normalize(s)[:7] + "****" + normalize(s)[-3:]) if normalize(s) else None,
        "network_prefix": lambda s: normalize(s)[4:7] if normalize(s) else None,
    }

def _phone_intl(i):
    return {
        "digits": lambda s: re.sub(r"\D", "", str(s)),
        "is_e164": lambda s: bool(re.fullmatch(r"\+[1-9]\d{7,14}", str(s).replace(" ", ""))),
        "mask": lambda s: str(s)[:4] + "****" + str(s)[-3:] if len(str(s)) > 7 else "****",
        "whatsapp_link": lambda s, text="": "https://wa.me/" + re.sub(r"\D", "", str(s)) + (("?text=" + urllib.parse.quote(text)) if text else ""),
        "tel_link": lambda s: "tel:" + re.sub(r"[^\d+]", "", str(s)),
    }

def _waec(i):
    grades = {"A1": 1, "B2": 2, "B3": 3, "C4": 4, "C5": 5, "C6": 6, "D7": 7, "E8": 8, "F9": 9}
    return {
        "grade_point": lambda g: grades.get(str(g).upper()),
        "is_credit": lambda g: grades.get(str(g).upper(), 99) <= 6,
        "is_distinction": lambda g: grades.get(str(g).upper(), 99) <= 2,
        "credits_count": lambda gs: sum(1 for g in gs if grades.get(str(g).upper(), 99) <= 6),
        "aggregate_best": lambda gs, n=5: sum(sorted(grades[str(g).upper()] for g in gs)[:int(n)]),
        "grades": lambda: list(grades),
    }

def _jamb(i):
    return {
        "total": lambda scores: sum(scores),
        "average": lambda scores: sum(scores) / len(scores),
        "is_valid_score": lambda s: 0 <= s <= 100,
        "aggregate": lambda jamb_total, post_utme_pct: jamb_total / 8 + post_utme_pct / 2,
        "grade_band": lambda total: "excellent" if total >= 300 else "good" if total >= 250 else "fair" if total >= 200 else "low",
    }

for _n, _d, _f in [
    ("finance", "Interest, compounding, ROI, CAGR and savings goals", _finance),
    ("loans", "Loan payment, total interest, amortisation schedule, payoff", _loans),
    ("budgeting", "50/30/20 split, runway, savings rate and expense shares", _budgeting),
    ("tax", "Flat/progressive tax, VAT add/extract and withholding", _tax),
    ("trading", "RR, position sizing, PnL, expectancy, Kelly and drawdown", _trading),
    ("indicators", "SMA/EMA/RSI/MACD/Bollinger/ATR/VWAP and engulfing checks", _indicators),
    ("risk", "VaR, Sharpe, max drawdown, profit factor and average R", _risk),
    ("portfolio", "Portfolio value, weights, rebalancing and yield", _portfolio),
    ("forex", "FX conversion, pips, spread, lots and margin", _forex),
    ("crypto_math", "Sats, market cap, multiples, ladder proceeds, APY/APR", _crypto_math),
    ("naira", "Naira formatting/parsing, kobo conversion and compact amounts", _naira),
    ("nigeria", "Nigerian states, capitals, geo-zones and fixed holidays", _nigeria),
    ("ng_phone", "Nigerian phone normalisation, validation and masking", _ng_phone),
    ("phone_intl", "E.164 checks, masking, WhatsApp and tel: links", _phone_intl),
    ("waec", "WAEC grade points, credits, distinctions and aggregates", _waec),
    ("jamb", "JAMB totals, aggregate score and grade bands", _jamb),
]:
    _reg(_n, "Finance & Nigeria", _d, True, _f)

# ------------------------------------------------------------- web/net ----
def _url(i):
    p = lambda u: urllib.parse.urlparse(str(u))
    return {
        "parse": lambda u: {"scheme": p(u).scheme, "host": p(u).hostname, "port": p(u).port,
                            "path": p(u).path, "query": p(u).query, "fragment": p(u).fragment},
        "host": lambda u: p(u).hostname,
        "path": lambda u: p(u).path,
        "scheme": lambda u: p(u).scheme,
        "is_valid": lambda u: bool(p(u).scheme in ("http", "https") and p(u).hostname),
        "join": lambda base, rel: urllib.parse.urljoin(str(base), str(rel)),
        "encode": lambda s: urllib.parse.quote(str(s), safe=""),
        "decode": lambda s: urllib.parse.unquote(str(s)),
        "query_params": lambda u: {k: v[0] if len(v) == 1 else v for k, v in urllib.parse.parse_qs(p(u).query).items()},
        "build_query": lambda params: urllib.parse.urlencode(params),
        "add_param": lambda u, k, v: str(u) + ("&" if "?" in str(u) else "?") + urllib.parse.urlencode({k: v}),
        "strip_tracking": lambda u: _strip_tracking(u),
        "domain": lambda u: ".".join((p(u).hostname or "").split(".")[-2:]),
        "subdomain": lambda u: ".".join((p(u).hostname or "").split(".")[:-2]),
    }
def _strip_tracking(u):
    parsed = urllib.parse.urlparse(str(u))
    keep = {k: v for k, v in urllib.parse.parse_qsl(parsed.query) if not k.startswith(("utm_", "fbclid", "gclid"))}
    return urllib.parse.urlunparse(parsed._replace(query=urllib.parse.urlencode(keep)))

def _querystring(i):
    return {
        "parse": lambda s: {k: v[0] if len(v) == 1 else v for k, v in urllib.parse.parse_qs(str(s).lstrip("?")).items()},
        "stringify": lambda d: urllib.parse.urlencode(d, doseq=True),
        "get": lambda s, k, default=None: urllib.parse.parse_qs(str(s).lstrip("?")).get(k, [default])[0],
    }

def _cookies(i):
    def parse(s):
        out = {}
        for part in str(s).split(";"):
            if "=" in part:
                k, v = part.split("=", 1); out[k.strip()] = v.strip()
        return out
    return {
        "parse": parse,
        "stringify": lambda d: "; ".join(f"{k}={v}" for k, v in d.items()),
        "build": lambda name, value, max_age=None, path="/", secure=False, http_only=False, same_site=None:
            f"{name}={value}; Path={path}" + (f"; Max-Age={int(max_age)}" if max_age else "") +
            ("; Secure" if secure else "") + ("; HttpOnly" if http_only else "") +
            (f"; SameSite={same_site}" if same_site else ""),
        "audit_flags": lambda set_cookie: {"http_only": "httponly" in str(set_cookie).lower(),
                                           "secure": "secure" in str(set_cookie).lower(),
                                           "same_site": "samesite" in str(set_cookie).lower()},
    }

def _headers(i):
    return {
        "parse": lambda text: {k.strip().lower(): v.strip() for k, v in
                               (line.split(":", 1) for line in str(text).splitlines() if ":" in line)},
        "stringify": lambda d: "\r\n".join(f"{k}: {v}" for k, v in d.items()),
        "get": lambda d, name, default=None: next((v for k, v in d.items() if k.lower() == name.lower()), default),
        "security_audit": lambda d: _security_header_audit(d),
        "content_type": lambda d: next((v.split(";")[0] for k, v in d.items() if k.lower() == "content-type"), None),
    }
def _security_header_audit(d):
    lower = {k.lower() for k in d}
    wanted = ["strict-transport-security", "content-security-policy", "x-content-type-options",
              "x-frame-options", "referrer-policy", "permissions-policy"]
    missing = [h for h in wanted if h not in lower]
    return {"present": [h for h in wanted if h in lower], "missing": missing,
            "grade": "A" if not missing else "B" if len(missing) <= 2 else "C" if len(missing) <= 4 else "F"}

_MIME = {".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".json": "application/json",
         ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif",
         ".svg": "image/svg+xml", ".pdf": "application/pdf", ".txt": "text/plain", ".md": "text/markdown",
         ".mp3": "audio/mpeg", ".mp4": "video/mp4", ".zip": "application/zip", ".csv": "text/csv",
         ".xml": "application/xml", ".wasm": "application/wasm", ".webp": "image/webp", ".ico": "image/x-icon"}
def _mime(i):
    return {
        "from_extension": lambda ext: _MIME.get("." + str(ext).lower().lstrip(".")),
        "from_filename": lambda name: _MIME.get(os.path.splitext(str(name))[1].lower(), "application/octet-stream"),
        "extension_for": lambda mime: next((k for k, v in _MIME.items() if v == mime), None),
        "is_image": lambda mime: str(mime).startswith("image/"),
        "is_text": lambda mime: str(mime).startswith("text/") or mime in ("application/json", "application/xml"),
        "all": lambda: dict(_MIME),
    }

def _user_agent(i):
    def parse(ua):
        ua = str(ua)
        browser = next((b for b in ("Edg", "OPR", "Chrome", "Firefox", "Safari") if b in ua), "unknown")
        os_name = next((o for o in ("Windows", "Android", "iPhone", "iPad", "Macintosh", "Linux") if o in ua), "unknown")
        return {"browser": {"Edg": "Edge", "OPR": "Opera"}.get(browser, browser), "os": os_name,
                "mobile": bool(re.search(r"Mobile|Android|iPhone", ua)),
                "bot": bool(re.search(r"bot|crawler|spider|slurp", ua, re.I))}
    return {"parse": parse, "is_bot": lambda ua: parse(ua)["bot"], "is_mobile": lambda ua: parse(ua)["mobile"]}

def _ipaddr(i):
    return {
        "is_valid": lambda s: _try_ip(s),
        "is_ipv4": lambda s: _try_ip(s, 4),
        "is_ipv6": lambda s: _try_ip(s, 6),
        "is_private": lambda s: ipaddress.ip_address(str(s)).is_private,
        "is_loopback": lambda s: ipaddress.ip_address(str(s)).is_loopback,
        "is_reserved": lambda s: ipaddress.ip_address(str(s)).is_reserved,
        "to_int": lambda s: int(ipaddress.ip_address(str(s))),
        "from_int": lambda n: str(ipaddress.ip_address(int(n))),
        "version": lambda s: ipaddress.ip_address(str(s)).version,
    }
def _try_ip(s, version=None):
    try:
        ip = ipaddress.ip_address(str(s))
        return version is None or ip.version == version
    except ValueError:
        return False

def _cidr(i):
    net = lambda s: ipaddress.ip_network(str(s), strict=False)
    return {
        "network_address": lambda s: str(net(s).network_address),
        "broadcast": lambda s: str(net(s).broadcast_address),
        "netmask": lambda s: str(net(s).netmask),
        "host_count": lambda s: net(s).num_addresses,
        "usable_hosts": lambda s: max(0, net(s).num_addresses - 2),
        "contains": lambda network, ip: ipaddress.ip_address(str(ip)) in net(network),
        "prefix_length": lambda s: net(s).prefixlen,
        "first_host": lambda s: str(list(net(s).hosts())[0]) if net(s).num_addresses > 2 else str(net(s).network_address),
        "last_host": lambda s: str(list(net(s).hosts())[-1]) if net(s).num_addresses > 2 else str(net(s).broadcast_address),
    }

_PORTS = {21: "FTP", 22: "SSH", 23: "Telnet", 25: "SMTP", 53: "DNS", 80: "HTTP", 110: "POP3",
          143: "IMAP", 443: "HTTPS", 445: "SMB", 993: "IMAPS", 995: "POP3S", 3306: "MySQL",
          3389: "RDP", 5432: "PostgreSQL", 6379: "Redis", 8080: "HTTP-alt", 8443: "HTTPS-alt", 27017: "MongoDB"}
def _ports(i):
    return {
        "service": lambda p: _PORTS.get(int(p)),
        "port_for": lambda name: next((p for p, n in _PORTS.items() if n.lower() == str(name).lower()), None),
        "is_valid": lambda p: 0 <= int(p) <= 65535,
        "is_well_known": lambda p: int(p) < 1024,
        "common": lambda: {str(k): v for k, v in _PORTS.items()},
        "parse_range": lambda s: _parse_port_range(s),
    }
def _parse_port_range(s):
    out = []
    for part in str(s).split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-"); out += list(range(int(a), int(b) + 1))
        elif part: out.append(int(part))
    return out

_STATUS = {200: "OK", 201: "Created", 204: "No Content", 301: "Moved Permanently", 302: "Found",
           304: "Not Modified", 400: "Bad Request", 401: "Unauthorized", 403: "Forbidden",
           404: "Not Found", 405: "Method Not Allowed", 409: "Conflict", 422: "Unprocessable Entity",
           429: "Too Many Requests", 500: "Internal Server Error", 502: "Bad Gateway",
           503: "Service Unavailable", 504: "Gateway Timeout"}
def _status_codes(i):
    return {
        "meaning": lambda code: _STATUS.get(int(code)),
        "category": lambda code: {1: "informational", 2: "success", 3: "redirect", 4: "client error", 5: "server error"}[int(code) // 100],
        "is_success": lambda code: 200 <= int(code) < 300,
        "is_redirect": lambda code: 300 <= int(code) < 400,
        "is_error": lambda code: int(code) >= 400,
        "all": lambda: {str(k): v for k, v in _STATUS.items()},
    }

def _forms(i):
    return {
        "encode": lambda d: urllib.parse.urlencode(d, doseq=True),
        "decode": lambda s: {k: v[0] if len(v) == 1 else v for k, v in urllib.parse.parse_qs(str(s)).items()},
        "multipart_boundary": lambda: "----XvnBoundary" + secrets.token_hex(8),
        "field": lambda name, value: f"{urllib.parse.quote(str(name))}={urllib.parse.quote(str(value))}",
    }

def _sitemap(i):
    return {
        "build": lambda urls: '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
            "\n".join(f"  <url><loc>{_html.escape(str(u))}</loc></url>" for u in urls) + "\n</urlset>",
        "parse": lambda xml: re.findall(r"<loc>([^<]+)</loc>", str(xml)),
    }

def _robots_txt(i):
    def parse(text):
        rules, agent = {}, None
        for line in str(text).splitlines():
            if ":" not in line: continue
            k, v = [p.strip() for p in line.split(":", 1)]
            if k.lower() == "user-agent": agent = v; rules.setdefault(agent, {"allow": [], "disallow": []})
            elif agent and k.lower() in ("allow", "disallow"): rules[agent][k.lower()].append(v)
            elif k.lower() == "sitemap": rules.setdefault("sitemaps", []).append(v)
        return rules
    return {"parse": parse,
            "build": lambda disallow=None, sitemap=None: "User-agent: *\n" +
                "\n".join(f"Disallow: {p}" for p in (disallow or [])) +
                (f"\nSitemap: {sitemap}" if sitemap else "")}

def _rss(i):
    return {
        "build": lambda title, link, items: '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>' +
            f"<title>{_html.escape(str(title))}</title><link>{_html.escape(str(link))}</link>" +
            "".join(f"<item><title>{_html.escape(str(it.get('title','')))}</title><link>{_html.escape(str(it.get('link','')))}</link>"
                    f"<description>{_html.escape(str(it.get('description','')))}</description></item>" for it in items) +
            "</channel></rss>",
        "parse_titles": lambda xml: re.findall(r"<item>.*?<title>([^<]+)</title>", str(xml), re.S),
    }

def _jwt_tools(i):
    def decode_part(part):
        return _json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))
    return {
        "decode_header": lambda token: decode_part(str(token).split(".")[0]),
        "decode_payload": lambda token: decode_part(str(token).split(".")[1]),
        "is_expired": lambda token, now=None: decode_part(str(token).split(".")[1]).get("exp", 0) < (now if now is not None else time.time()),
        "algorithm": lambda token: decode_part(str(token).split(".")[0]).get("alg"),
        "audit": lambda token: _jwt_audit(token, decode_part),
        "sign_hs256": lambda payload, secret: _jwt_sign(payload, secret),
        "verify_hs256": lambda token, secret: _jwt_verify(token, secret),
    }
def _jwt_audit(token, decode_part):
    parts = str(token).split(".")
    if len(parts) != 3: return {"valid_format": False, "issues": ["not three parts"]}
    header, payload = decode_part(parts[0]), decode_part(parts[1])
    issues = []
    if header.get("alg") in (None, "none"): issues.append("alg=none or missing")
    if "exp" not in payload: issues.append("missing exp")
    elif payload["exp"] < time.time(): issues.append("expired")
    if not parts[2]: issues.append("empty signature")
    return {"valid_format": True, "header": header, "payload": payload, "issues": issues}
def _jwt_sign(payload, secret):
    enc = lambda obj: base64.urlsafe_b64encode(_json.dumps(obj, separators=(",", ":")).encode()).decode().rstrip("=")
    signing = enc({"alg": "HS256", "typ": "JWT"}) + "." + enc(payload)
    sig = _hmac.new(str(secret).encode(), signing.encode(), hashlib.sha256).digest()
    return signing + "." + base64.urlsafe_b64encode(sig).decode().rstrip("=")
def _jwt_verify(token, secret):
    try:
        signing, sig = str(token).rsplit(".", 1)
        expected = base64.urlsafe_b64encode(_hmac.new(str(secret).encode(), signing.encode(), hashlib.sha256).digest()).decode().rstrip("=")
        return _hmac.compare_digest(sig, expected)
    except Exception:
        return False

def _oauth_pkce(i):
    return {
        "verifier": lambda: base64.urlsafe_b64encode(secrets.token_bytes(32)).decode().rstrip("="),
        "challenge": lambda verifier: base64.urlsafe_b64encode(hashlib.sha256(str(verifier).encode()).digest()).decode().rstrip("="),
        "state": lambda: secrets.token_urlsafe(16),
        "auth_url": lambda base, client_id, redirect_uri, scope, state, challenge:
            str(base) + "?" + urllib.parse.urlencode({"response_type": "code", "client_id": client_id,
                "redirect_uri": redirect_uri, "scope": scope, "state": state,
                "code_challenge": challenge, "code_challenge_method": "S256"}),
    }

for _n, _d, _f in [
    ("url", "URL parsing, building, encoding and tracking-param stripping", _url),
    ("querystring", "Query string parse/stringify/get", _querystring),
    ("cookies", "Cookie parsing, building and flag auditing", _cookies),
    ("headers", "HTTP header parsing and security-header grading", _headers),
    ("mime", "MIME types by extension/filename and category checks", _mime),
    ("user_agent", "User-Agent browser/OS/mobile/bot detection", _user_agent),
    ("ipaddr", "IP address validation, private/loopback checks, int conversion", _ipaddr),
    ("cidr", "CIDR network maths: hosts, broadcast, containment", _cidr),
    ("ports", "Well-known ports, services and port-range parsing", _ports),
    ("status_codes", "HTTP status meanings and categories", _status_codes),
    ("forms", "Form URL-encoding/decoding and multipart boundaries", _forms),
    ("sitemap", "XML sitemap building and URL extraction", _sitemap),
    ("robots_txt", "robots.txt parsing and building", _robots_txt),
    ("rss", "RSS feed building and item-title extraction", _rss),
    ("jwt_tools", "JWT decode/audit plus HS256 sign and verify", _jwt_tools),
    ("oauth_pkce", "OAuth PKCE verifier/challenge/state and auth URL building", _oauth_pkce),
]:
    _reg(_n, "Web & network", _d, True, _f)

# -------------------------------------------------------------- security ----
def _passwords(i):
    def strength(pw):
        score = sum([len(pw) >= 8, len(pw) >= 12, bool(re.search(r"[a-z]", pw)),
                     bool(re.search(r"[A-Z]", pw)), bool(re.search(r"\d", pw)),
                     bool(re.search(r"[^A-Za-z0-9]", pw))])
        return {"score": score, "label": ["very weak","weak","weak","fair","good","strong","excellent"][score],
                "length": len(pw)}
    return {
        "generate": lambda length=16, symbols=True: "".join(secrets.choice(
            string.ascii_letters + string.digits + ("!@#$%^&*" if symbols else "")) for _ in range(int(length))),
        "passphrase": lambda words, count=4, sep="-": sep.join(secrets.choice(words) for _ in range(int(count))),
        "strength": strength,
        "entropy_bits": lambda pw: len(pw) * math.log2(len(set(pw)) or 1),
        "hash": lambda pw, salt=None: _pw_hash(pw, salt),
        "verify": lambda pw, stored: _pw_verify(pw, stored),
    }
def _pw_hash(pw, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", str(pw).encode(), bytes.fromhex(salt), 100_000).hex()
    return f"pbkdf2$100000${salt}${digest}"
def _pw_verify(pw, stored):
    try:
        _, iters, salt, digest = str(stored).split("$")
        calc = hashlib.pbkdf2_hmac("sha256", str(pw).encode(), bytes.fromhex(salt), int(iters)).hex()
        return _hmac.compare_digest(calc, digest)
    except Exception:
        return False

def _hashing(i):
    h = lambda algo: (lambda data: hashlib.new(algo, data if isinstance(data, bytes) else stringify(data).encode()).hexdigest())
    return {
        "md5": h("md5"), "sha1": h("sha1"), "sha224": h("sha224"), "sha256": h("sha256"),
        "sha384": h("sha384"), "sha512": h("sha512"), "sha3_256": h("sha3_256"),
        "blake2b": h("blake2b"), "blake2s": h("blake2s"),
        "hash": lambda algo, data: h(algo)(data),
        "algorithms": lambda: sorted(hashlib.algorithms_guaranteed),
        "identify": _identify_hash,
        "compare": lambda a, b: _hmac.compare_digest(str(a), str(b)),
    }
def _identify_hash(s):
    s = str(s).strip()
    if not re.fullmatch(r"[0-9a-fA-F]+", s): return "unknown"
    return {32: "MD5", 40: "SHA-1", 56: "SHA-224", 64: "SHA-256", 96: "SHA-384", 128: "SHA-512"}.get(len(s), "unknown")

def _otp(i):
    return {
        "numeric": lambda digits=6: "".join(secrets.choice(string.digits) for _ in range(int(digits))),
        "alpha": lambda length=6: "".join(secrets.choice(string.ascii_uppercase) for _ in range(int(length))),
        "alphanumeric": lambda length=8: "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(int(length))),
        "pin": lambda digits=4: "".join(secrets.choice(string.digits) for _ in range(int(digits))),
    }

def _totp(i):
    def code(secret_b32, at=None, digits=6, period=30):
        key = base64.b32decode(str(secret_b32).upper() + "=" * (-len(str(secret_b32)) % 8))
        counter = int((at if at is not None else time.time()) // period)
        digest = _hmac.new(key, counter.to_bytes(8, "big"), hashlib.sha1).digest()
        offset = digest[-1] & 0x0F
        value = int.from_bytes(digest[offset:offset + 4], "big") & 0x7FFFFFFF
        return str(value % (10 ** int(digits))).zfill(int(digits))
    return {
        "secret": lambda: base64.b32encode(secrets.token_bytes(20)).decode().rstrip("="),
        "code": code,
        "verify": lambda secret_b32, given, at=None: any(
            _hmac.compare_digest(code(secret_b32, (at if at is not None else time.time()) + delta * 30), str(given))
            for delta in (-1, 0, 1)),
        "uri": lambda secret_b32, account, issuer: f"otpauth://totp/{urllib.parse.quote(str(issuer))}:{urllib.parse.quote(str(account))}?secret={secret_b32}&issuer={urllib.parse.quote(str(issuer))}",
    }

def _tokens(i):
    return {
        "hex": lambda n=32: secrets.token_hex(int(n)),
        "urlsafe": lambda n=32: secrets.token_urlsafe(int(n)),
        "bytes": lambda n=32: secrets.token_bytes(int(n)),
        "api_key": lambda prefix="xvn": f"{prefix}_{secrets.token_urlsafe(24)}",
        "session_id": lambda: secrets.token_urlsafe(32),
        "compare": lambda a, b: _hmac.compare_digest(str(a), str(b)),
        "mask": lambda token, keep=4: str(token)[:keep] + "…" + str(token)[-keep:] if len(str(token)) > keep * 2 else "…",
    }

def _validation(i):
    return {
        "email": lambda s: bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", str(s))),
        "url": lambda s: _url(i)["is_valid"](s),
        "username": lambda s: bool(re.fullmatch(r"[A-Za-z0-9_]{3,30}", str(s))),
        "strong_password": lambda s: len(str(s)) >= 12 and bool(re.search(r"[a-z]", str(s))) and bool(re.search(r"[A-Z]", str(s))) and bool(re.search(r"\d", str(s))),
        "credit_card": lambda s: _luhn_valid(s) and 13 <= len(re.sub(r"\D", "", str(s))) <= 19,
        "ipv4": lambda s: _try_ip(s, 4),
        "hex_color": lambda s: bool(re.fullmatch(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})", str(s))),
        "slug": lambda s: _slug(i)["is_slug"](s),
        "date_iso": lambda s: _is_iso_date(s),
        "required": lambda d, fields: [f for f in fields if not truthy(d.get(f))],
        "length_between": lambda s, lo, hi: lo <= len(str(s)) <= hi,
        "one_of": lambda v, options: v in options,
    }
def _is_iso_date(s):
    try: date.fromisoformat(str(s)); return True
    except ValueError: return False

def _sanitise(i):
    return {
        "html": lambda s: _html.escape(str(s), quote=True),
        "strip_tags": lambda s: re.sub(r"<[^>]+>", "", str(s)),
        "sql_like": lambda s: str(s).replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_"),
        "filename": lambda s: re.sub(r"[^A-Za-z0-9._-]+", "-", str(s)).strip("-."),
        "shell_arg": lambda s: "'" + str(s).replace("'", "'\\''") + "'",
        "remove_control": lambda s: "".join(c for c in str(s) if c.isprintable() or c in "\n\t"),
        "collapse_spaces": lambda s: re.sub(r"\s+", " ", str(s)).strip(),
        "digits_only": lambda s: re.sub(r"\D", "", str(s)),
    }

def _secrets_scan(i):
    patterns = {
        "aws_access_key": r"AKIA[0-9A-Z]{16}",
        "github_token": r"gh[pousr]_[A-Za-z0-9]{20,}",
        "slack_token": r"xox[baprs]-[A-Za-z0-9-]{10,}",
        "google_api_key": r"AIza[0-9A-Za-z_-]{35}",
        "private_key": r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
        "jwt": r"eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+",
        "generic_assignment": r"(?i)(?:api[_-]?key|secret|password|token)\s*[:=]\s*['\"][^'\"]{8,}['\"]",
    }
    def scan(text):
        out = []
        for kind, pat in patterns.items():
            for m in re.finditer(pat, str(text)):
                out.append({"kind": kind, "preview": m.group(0)[:4] + "…" + m.group(0)[-2:],
                            "line": str(text)[:m.start()].count("\n") + 1})
        return out
    return {"scan": scan, "kinds": lambda: sorted(patterns),
            "has_secrets": lambda text: len(scan(text)) > 0}

for _n, _d, _f in [
    ("passwords", "Password generation, strength, PBKDF2 hash and verify", _passwords),
    ("hashing", "MD5/SHA family/BLAKE2 digests and hash identification", _hashing),
    ("otp", "One-time numeric/alpha/alphanumeric codes and PINs", _otp),
    ("totp", "TOTP authenticator secrets, codes, verify and otpauth URIs", _totp),
    ("tokens", "Secure token/API-key/session generation and masking", _tokens),
    ("validation", "Email/URL/username/card/IP/color/date validators", _validation),
    ("sanitise", "HTML/SQL/filename/shell escaping and text cleaning", _sanitise),
    ("secrets_scan", "Scan text for leaked keys/tokens (redacted findings)", _secrets_scan),
]:
    _reg(_n, "Security", _d, True, _f)

# ---------------------------------------------------------- files/system ----
# These touch the filesystem / process / environment: NOT sandbox-safe.
def _paths(i):
    return {
        "join": lambda *parts: os.path.join(*[stringify(p) for p in parts]),
        "basename": lambda p: os.path.basename(str(p)),
        "dirname": lambda p: os.path.dirname(str(p)),
        "extension": lambda p: os.path.splitext(str(p))[1],
        "stem": lambda p: os.path.splitext(os.path.basename(str(p)))[0],
        "absolute": lambda p: os.path.abspath(str(p)),
        "normalize": lambda p: os.path.normpath(str(p)),
        "is_absolute": lambda p: os.path.isabs(str(p)),
        "relative": lambda p, start=".": os.path.relpath(str(p), str(start)),
        "with_extension": lambda p, ext: os.path.splitext(str(p))[0] + (ext if str(ext).startswith(".") else "." + str(ext)),
        "home": lambda: os.path.expanduser("~"),
        "expand": lambda p: os.path.expanduser(os.path.expandvars(str(p))),
    }

def _fileinfo(i):
    return {
        "exists": lambda p: os.path.exists(str(p)),
        "is_file": lambda p: os.path.isfile(str(p)),
        "is_dir": lambda p: os.path.isdir(str(p)),
        "size": lambda p: os.path.getsize(str(p)),
        "size_human": lambda p: _bytes_human(os.path.getsize(str(p))),
        "modified": lambda p: os.path.getmtime(str(p)),
        "created": lambda p: os.path.getctime(str(p)),
        "read_text": lambda p: open(str(p), encoding="utf-8").read(),
        "read_lines": lambda p: open(str(p), encoding="utf-8").read().splitlines(),
        "write_text": lambda p, content: (open(str(p), "w", encoding="utf-8").write(stringify(content)), True)[1],
        "append_text": lambda p, content: (open(str(p), "a", encoding="utf-8").write(stringify(content)), True)[1],
        "read_bytes": lambda p: open(str(p), "rb").read(),
        "write_bytes": lambda p, data: (open(str(p), "wb").write(data if isinstance(data, bytes) else stringify(data).encode()), True)[1],
        "sha256": lambda p: hashlib.sha256(open(str(p), "rb").read()).hexdigest(),
        "line_count": lambda p: len(open(str(p), encoding="utf-8", errors="replace").read().splitlines()),
    }

def _directory(i):
    import glob as _glob, shutil
    return {
        "list": lambda p=".": sorted(os.listdir(str(p))),
        "files": lambda p=".": sorted(f for f in os.listdir(str(p)) if os.path.isfile(os.path.join(str(p), f))),
        "dirs": lambda p=".": sorted(f for f in os.listdir(str(p)) if os.path.isdir(os.path.join(str(p), f))),
        "glob": lambda pattern, root=".": sorted(os.path.relpath(p, str(root)) for p in _glob.glob(os.path.join(str(root), str(pattern)), recursive=True)),
        "walk": lambda p=".": [os.path.join(root, f) for root, _, files in os.walk(str(p)) for f in files],
        "mkdir": lambda p: (os.makedirs(str(p), exist_ok=True), True)[1],
        "copy": lambda src, dst: (shutil.copy(str(src), str(dst)), True)[1],
        "move": lambda src, dst: (shutil.move(str(src), str(dst)), True)[1],
        "remove_file": lambda p: (os.remove(str(p)), True)[1],
        "total_size": lambda p=".": sum(os.path.getsize(os.path.join(root, f)) for root, _, files in os.walk(str(p)) for f in files),
        "cwd": lambda: os.getcwd(),
        "chdir": lambda p: (os.chdir(str(p)), os.getcwd())[1],
    }

def _archive(i):
    import io as _io, tarfile, zipfile
    def zip_bytes(files):
        buf = _io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for name, content in files.items():
                z.writestr(str(name), content if isinstance(content, bytes) else stringify(content))
        return buf.getvalue()
    def unzip_bytes(data):
        with zipfile.ZipFile(_io.BytesIO(data)) as z:
            return {name: z.read(name) for name in z.namelist()}
    def tar_bytes(files):
        buf = _io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as t:
            for name, content in files.items():
                raw = content if isinstance(content, bytes) else stringify(content).encode()
                info = tarfile.TarInfo(str(name)); info.size = len(raw)
                t.addfile(info, _io.BytesIO(raw))
        return buf.getvalue()
    def untar_bytes(data):
        with tarfile.open(fileobj=_io.BytesIO(data), mode="r:gz") as t:
            return {m.name: t.extractfile(m).read() for m in t.getmembers() if m.isfile()}
    return {"zip_bytes": zip_bytes, "unzip_bytes": unzip_bytes,
            "tar_gz_bytes": tar_bytes, "untar_gz_bytes": untar_bytes,
            "zip_list": lambda data: zipfile.ZipFile(_io.BytesIO(data)).namelist()}

def _environment(i):
    return {
        "get": lambda k, default=None: os.environ.get(str(k), default),
        "set": lambda k, v: (os.environ.__setitem__(str(k), stringify(v)), True)[1],
        "has": lambda k: str(k) in os.environ,
        "all": lambda: dict(os.environ),
        "path_entries": lambda: os.environ.get("PATH", "").split(os.pathsep),
        "home": lambda: os.path.expanduser("~"),
        "user": lambda: os.environ.get("USER") or os.environ.get("USERNAME"),
        "shell": lambda: os.environ.get("SHELL"),
    }

def _platform_info(i):
    import platform
    return {
        "system": lambda: platform.system(),
        "release": lambda: platform.release(),
        "machine": lambda: platform.machine(),
        "processor": lambda: platform.processor(),
        "python_version": lambda: platform.python_version(),
        "is_windows": lambda: platform.system() == "Windows",
        "is_linux": lambda: platform.system() == "Linux",
        "is_macos": lambda: platform.system() == "Darwin",
        "cpu_count": lambda: os.cpu_count(),
        "hostname": lambda: platform.node(),
    }

def _process(i):
    import subprocess
    def run(cmd, timeout=30):
        done = subprocess.run([stringify(c) for c in cmd], capture_output=True, text=True, timeout=float(timeout))
        return {"code": done.returncode, "stdout": done.stdout, "stderr": done.stderr}
    return {"run": run, "pid": lambda: os.getpid(),
            "which": lambda name: __import__("shutil").which(str(name))}

def _logging(i):
    def log(level, message):
        line = f"[{datetime.now().isoformat(timespec='seconds')}] {level.upper()} {message}"
        print(line)
        return line
    return {
        "info": lambda m: log("info", m), "warn": lambda m: log("warn", m),
        "error": lambda m: log("error", m), "debug": lambda m: log("debug", m),
        "format": lambda level, m: f"[{datetime.now().isoformat(timespec='seconds')}] {str(level).upper()} {m}",
    }

def _config(i):
    return {
        "load_json": lambda p: _json.load(open(str(p), encoding="utf-8")),
        "save_json": lambda p, data: (open(str(p), "w", encoding="utf-8").write(_json.dumps(data, indent=2, default=stringify)), True)[1],
        "load_ini": lambda p: _ini(i)["parse"](open(str(p), encoding="utf-8").read()),
        "load_env": lambda p: _envfile(i)["parse"](open(str(p), encoding="utf-8").read()),
        "get": lambda d, path, default=None: _get_path(d, path, default),
    }

def _tempfiles(i):
    import tempfile
    return {
        "temp_dir": lambda: tempfile.gettempdir(),
        "make_temp_file": lambda suffix=".txt": tempfile.mkstemp(suffix=str(suffix))[1],
        "make_temp_dir": lambda: tempfile.mkdtemp(),
        "unique_name": lambda prefix="xvn": f"{prefix}-{secrets.token_hex(6)}",
    }

for _n, _d, _f in [
    ("paths", "Path joining, splitting, extensions and normalisation", _paths),
    ("fileinfo", "File existence, size, read/write text and bytes, hashing", _fileinfo),
    ("directory", "List/glob/walk directories, copy/move/remove, total size", _directory),
    ("archive", "In-memory zip and tar.gz creation and extraction", _archive),
    ("environment", "Environment variables: get/set/has/PATH/home/user", _environment),
    ("platform_info", "OS, machine, CPU count and Python version info", _platform_info),
    ("process", "Run subprocesses (argv list), pid and which lookup", _process),
    ("logging", "Timestamped info/warn/error/debug log lines", _logging),
    ("config", "Load/save JSON, INI and .env config files", _config),
    ("tempfiles", "Temporary files/directories and unique names", _tempfiles),
]:
    _reg(_n, "Files & system", _d, False, _f)

# ----------------------------------------------------------- science/misc ----
def _colors(i):
    def hex_to_rgb(s):
        s = str(s).lstrip("#")
        if len(s) == 3: s = "".join(c * 2 for c in s)
        return [int(s[k:k+2], 16) for k in (0, 2, 4)]
    return {
        "hex_to_rgb": hex_to_rgb,
        "rgb_to_hex": lambda r, g, b: "#%02x%02x%02x" % (int(r), int(g), int(b)),
        "rgb_to_hsl": lambda r, g, b: list(colorsys.rgb_to_hls(r / 255, g / 255, b / 255)),
        "hsl_to_rgb": lambda h, s, l: [round(c * 255) for c in colorsys.hls_to_rgb(h, l, s)],
        "lighten": lambda hex_color, amount=0.1: _shade(hex_color, amount),
        "darken": lambda hex_color, amount=0.1: _shade(hex_color, -amount),
        "mix": lambda a, b, t=0.5: "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(hex_to_rgb(a), hex_to_rgb(b))),
        "luminance": lambda hex_color: (lambda r, g, b: 0.2126 * r + 0.7152 * g + 0.0722 * b)(*[c / 255 for c in hex_to_rgb(hex_color)]),
        "is_dark": lambda hex_color: _colors(i)["luminance"](hex_color) < 0.5,
        "contrast_ratio": _contrast_ratio,
        "named": lambda: {"black": "#000000", "white": "#ffffff", "red": "#ff0000", "green": "#008000",
                          "blue": "#0000ff", "gold": "#ffd700", "cream": "#fffdd0", "olive": "#808000",
                          "burgundy": "#800020", "silver": "#c0c0c0"},
    }
def _shade(hex_color, amount):
    s = str(hex_color).lstrip("#")
    rgb = [int(s[k:k+2], 16) for k in (0, 2, 4)]
    out = [round(_clamp(c + (255 - c) * amount if amount > 0 else c * (1 + amount), 0, 255)) for c in rgb]
    return "#%02x%02x%02x" % tuple(out)
def _contrast_ratio(a, b):
    def lum(hex_color):
        s = str(hex_color).lstrip("#")
        channels = []
        for k in (0, 2, 4):
            c = int(s[k:k+2], 16) / 255
            channels.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
        return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)

def _physics(i):
    return {
        "velocity": lambda distance, time_s: distance / time_s,
        "acceleration": lambda v0, v1, time_s: (v1 - v0) / time_s,
        "force": lambda mass, accel: mass * accel,
        "kinetic_energy": lambda mass, velocity: 0.5 * mass * velocity ** 2,
        "potential_energy": lambda mass, height, g=9.81: mass * g * height,
        "momentum": lambda mass, velocity: mass * velocity,
        "ohm_voltage": lambda current, resistance: current * resistance,
        "ohm_current": lambda voltage, resistance: voltage / resistance,
        "power_electrical": lambda voltage, current: voltage * current,
        "wave_speed": lambda frequency, wavelength: frequency * wavelength,
        "free_fall_distance": lambda time_s, g=9.81: 0.5 * g * time_s ** 2,
        "projectile_range": lambda v, angle_deg, g=9.81: v ** 2 * math.sin(math.radians(2 * angle_deg)) / g,
        "density": lambda mass, volume: mass / volume,
        "pressure": lambda force, area: force / area,
    }

def _chemistry(i):
    masses = {"H": 1.008, "C": 12.011, "N": 14.007, "O": 15.999, "Na": 22.990, "Mg": 24.305,
              "Al": 26.982, "Si": 28.085, "P": 30.974, "S": 32.06, "Cl": 35.45, "K": 39.098,
              "Ca": 40.078, "Fe": 55.845, "Cu": 63.546, "Zn": 65.38, "Ag": 107.87, "Au": 196.97, "Pb": 207.2}
    def molar_mass(formula):
        return sum(masses[el] * int(n or 1) for el, n in re.findall(r"([A-Z][a-z]?)(\d*)", str(formula)) if el in masses)
    return {
        "molar_mass": molar_mass,
        "moles": lambda grams, formula: grams / molar_mass(formula),
        "ph": lambda h_concentration: -math.log10(h_concentration),
        "h_concentration": lambda ph: 10 ** -ph,
        "is_acid": lambda ph: ph < 7, "is_base": lambda ph: ph > 7,
        "element_mass": lambda symbol: masses.get(str(symbol)),
        "elements": lambda: sorted(masses),
    }

def _geography(i):
    return {
        "haversine_km": _haversine,
        "bearing_deg": _bearing,
        "destination": _destination,
        "hemisphere": lambda lat: "north" if lat >= 0 else "south",
        "continent_of_nigeria": lambda: "Africa",
        "distance_miles": lambda a, b: _haversine(a, b) * 0.621371,
        "speed_kmh": lambda distance_km, hours: distance_km / hours,
        "eta_hours": lambda distance_km, speed_kmh: distance_km / speed_kmh,
    }

def _health(i):
    return {
        "bmi": lambda weight_kg, height_m: weight_kg / height_m ** 2,
        "bmi_category": lambda bmi: "underweight" if bmi < 18.5 else "healthy" if bmi < 25 else "overweight" if bmi < 30 else "obese",
        "bmr_male": lambda weight_kg, height_cm, age: 10 * weight_kg + 6.25 * height_cm - 5 * age + 5,
        "bmr_female": lambda weight_kg, height_cm, age: 10 * weight_kg + 6.25 * height_cm - 5 * age - 161,
        "water_litres": lambda weight_kg: weight_kg * 0.033,
        "max_heart_rate": lambda age: 220 - age,
        "target_heart_rate": lambda age, pct=0.7: (220 - age) * pct,
        "calories_burned": lambda met, weight_kg, hours: met * weight_kg * hours,
        "ideal_weight_range": lambda height_m: [18.5 * height_m ** 2, 24.9 * height_m ** 2],
    }

def _cooking(i):
    return {
        "cups_to_ml": lambda cups: cups * 236.588,
        "ml_to_cups": lambda ml: ml / 236.588,
        "tbsp_to_ml": lambda tbsp: tbsp * 14.787,
        "tsp_to_ml": lambda tsp: tsp * 4.929,
        "scale_recipe": lambda ingredients, factor: {k: v * factor for k, v in ingredients.items()},
        "oven_f_to_c": lambda f: round((f - 32) * 5 / 9),
        "oven_c_to_f": lambda c: round(c * 9 / 5 + 32),
        "rice_water_ratio": lambda cups_rice, ratio=1.5: cups_rice * ratio,
    }

def _music_theory(i):
    notes = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    return {
        "note_frequency": lambda semitones_from_a4: 440 * 2 ** (semitones_from_a4 / 12),
        "midi_to_frequency": lambda midi: 440 * 2 ** ((midi - 69) / 12),
        "midi_to_note": lambda midi: notes[int(midi) % 12] + str(int(midi) // 12 - 1),
        "major_scale": lambda root: [notes[(notes.index(root) + step) % 12] for step in (0, 2, 4, 5, 7, 9, 11)],
        "minor_scale": lambda root: [notes[(notes.index(root) + step) % 12] for step in (0, 2, 3, 5, 7, 8, 10)],
        "major_chord": lambda root: [notes[(notes.index(root) + step) % 12] for step in (0, 4, 7)],
        "minor_chord": lambda root: [notes[(notes.index(root) + step) % 12] for step in (0, 3, 7)],
        "bpm_to_ms_per_beat": lambda bpm: 60000 / bpm,
        "bar_duration_seconds": lambda bpm, beats_per_bar=4: beats_per_bar * 60 / bpm,
        "beats_per_bar_ms": lambda bpm, beats=4: beats * 60000 / bpm,
        "notes": lambda: list(notes),
    }

def _sports(i):
    return {
        "points_per_game": lambda points, games: points / games,
        "win_percent": lambda wins, games: wins / games * 100,
        "goal_difference": lambda scored, conceded: scored - conceded,
        "league_points": lambda wins, draws: wins * 3 + draws,
        "pace_min_per_km": lambda minutes, km: minutes / km,
        "speed_kmh": lambda km, hours: km / hours,
        "batting_average": lambda runs, innings: runs / innings,
        "strike_rate": lambda runs, balls: runs / balls * 100,
    }

def _games(i):
    return {
        "dice_roll": lambda sides=6, count=1: [random.randint(1, int(sides)) for _ in range(int(count))],
        "coin_flip": lambda: random.choice(["heads", "tails"]),
        "shuffle": lambda xs: random.sample(list(xs), len(xs)),
        "choice": lambda xs: random.choice(list(xs)),
        "sample": lambda xs, n: random.sample(list(xs), int(n)),
        "deck": lambda: [f"{rank}{suit}" for suit in "♠♥♦♣" for rank in ["A","2","3","4","5","6","7","8","9","10","J","Q","K"]],
        "deal": lambda players, cards_each=5: _deal(int(players), int(cards_each)),
        "seed": lambda s: (random.seed(s), True)[1],
        "random_int": lambda a, b: random.randint(int(a), int(b)),
        "random_float": lambda a=0, b=1: random.uniform(a, b),
        "weighted_choice": lambda options, weights: random.choices(list(options), weights=list(weights))[0],
    }
def _deal(players, cards_each):
    deck = [f"{rank}{suit}" for suit in "♠♥♦♣" for rank in ["A","2","3","4","5","6","7","8","9","10","J","Q","K"]]
    random.shuffle(deck)
    return [deck[p * cards_each:(p + 1) * cards_each] for p in range(players)]

def _chess(i):
    values = {"p": 1, "n": 3, "b": 3, "r": 5, "q": 9, "k": 0}
    return {
        "piece_value": lambda piece: values.get(str(piece).lower()),
        "material": lambda pieces: sum(values.get(str(p).lower(), 0) for p in pieces),
        "square_color": lambda square: "dark" if (ord(square[0]) - 97 + int(square[1])) % 2 == 0 else "light",
        "is_valid_square": lambda s: bool(re.fullmatch(r"[a-h][1-8]", str(s))),
        "files": lambda: list("abcdefgh"),
        "starting_fen": lambda: "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
    }

def _sudoku(i):
    def is_valid_grid(grid):
        rows = [list(map(int, str(r))) for r in grid]
        for r in rows:
            vals = [v for v in r if v]
            if len(vals) != len(set(vals)): return False
        for c in range(9):
            vals = [rows[r][c] for r in range(9) if rows[r][c]]
            if len(vals) != len(set(vals)): return False
        for br in range(0, 9, 3):
            for bc in range(0, 9, 3):
                vals = [rows[r][c] for r in range(br, br + 3) for c in range(bc, bc + 3) if rows[r][c]]
                if len(vals) != len(set(vals)): return False
        return True
    return {"is_valid_grid": is_valid_grid,
            "is_solved": lambda grid: is_valid_grid(grid) and all("0" not in str(r) for r in grid),
            "empty_cells": lambda grid: sum(str(r).count("0") for r in grid)}

for _n, _d, _f in [
    ("colors", "Hex/RGB/HSL conversion, lighten/darken/mix, contrast ratio", _colors),
    ("physics", "Motion, energy, momentum, electricity and waves", _physics),
    ("chemistry", "Molar mass, moles, pH and element masses", _chemistry),
    ("geography", "Earth distance/bearing/destination and travel maths", _geography),
    ("health", "BMI, BMR, water, heart-rate and calorie estimates", _health),
    ("cooking", "Kitchen volume conversions, recipe scaling, oven temps", _cooking),
    ("music_theory", "Scales, chords, MIDI/frequency and BPM timing", _music_theory),
    ("sports", "League points, win %, pace and batting stats", _sports),
    ("games", "Dice, coin, shuffle, cards/dealing and random choice", _games),
    ("chess", "Piece values, material count and square helpers", _chess),
    ("sudoku", "Sudoku grid validity, solved and empty-cell checks", _sudoku),
]:
    _reg(_n, "Science & life", _d, True, _f)

# -------------------------------------------------------------- dev tools ----
def _assertions(i):
    def check(cond, message="assertion failed"):
        if not truthy(cond): raise XvnError(stringify(message))
        return True
    return {
        "assert_true": check,
        "assert_false": lambda cond, m="expected false": check(not truthy(cond), m),
        "assert_equal": lambda a, b, m=None: check(a == b, m or f"{stringify(a)} != {stringify(b)}"),
        "assert_not_equal": lambda a, b: check(a != b, "values are equal"),
        "assert_contains": lambda container, item: check(item in container, "missing item"),
        "assert_close": lambda a, b, tol=1e-9: check(abs(a - b) <= tol, f"{a} not close to {b}"),
        "assert_raises": lambda fn: _assert_raises(i, fn),
    }
def _assert_raises(i, fn):
    try:
        _call(i, fn, [])
    except Exception:
        return True
    raise XvnError("expected an error but none was raised")

def _testing(i):
    def run(cases):
        results = []
        for name, fn in cases.items():
            try:
                _call(i, fn, []); results.append({"name": name, "passed": True, "error": None})
            except Exception as e:
                results.append({"name": name, "passed": False, "error": str(e)})
        return {"passed": sum(1 for r in results if r["passed"]), "failed": sum(1 for r in results if not r["passed"]),
                "total": len(results), "results": results}
    return {"run": run,
            "summary": lambda report: f"{report['passed']}/{report['total']} passed"}

def _benchmarking(i):
    def bench(fn, runs=100):
        start = time.perf_counter()
        for _ in range(int(runs)): _call(i, fn, [])
        total = time.perf_counter() - start
        return {"runs": int(runs), "total_seconds": total, "per_run_ms": total / int(runs) * 1000}
    return {"bench": bench,
            "time_once": lambda fn: _time_once(i, fn)}
def _time_once(i, fn):
    start = time.perf_counter(); result = _call(i, fn, [])
    return {"result": result, "seconds": time.perf_counter() - start}

def _diff(i):
    import difflib
    return {
        "unified": lambda a, b, name="text": "\n".join(difflib.unified_diff(
            str(a).splitlines(), str(b).splitlines(), fromfile=name + " (old)", tofile=name + " (new)", lineterm="")),
        "similarity": lambda a, b: difflib.SequenceMatcher(None, str(a), str(b)).ratio(),
        "changed_lines": lambda a, b: sum(1 for line in difflib.unified_diff(str(a).splitlines(), str(b).splitlines(), lineterm="")
                                          if line[:1] in "+-" and not line.startswith(("+++", "---"))),
        "word_diff": lambda a, b: [w for w in str(b).split() if w not in str(a).split()],
    }

_FIRST = ["Adaeze","Chidi","Fatima","Emeka","Aisha","Tunde","Ngozi","Ibrahim","Funke","Segun","Halima","Obinna","Blessing","Yusuf","Kemi","Chiamaka","Musa","Titilayo","Ifeanyi","Zainab"]
_LAST = ["Okafor","Bello","Adeyemi","Nwosu","Ibrahim","Ogunleye","Eze","Abubakar","Okonkwo","Bakare","Aliyu","Chukwu","Oyelaran","Sule","Adebayo","Onyema","Garba","Falana","Obi","Lawal"]
def _faker(i):
    rng = random.Random()
    return {
        "seed": lambda s: (rng.seed(s), True)[1],
        "first_name": lambda: rng.choice(_FIRST),
        "last_name": lambda: rng.choice(_LAST),
        "full_name": lambda: rng.choice(_FIRST) + " " + rng.choice(_LAST),
        "email": lambda: (rng.choice(_FIRST) + "." + rng.choice(_LAST)).lower() + "@example.com",
        "phone_ng": lambda: "+234" + rng.choice("789") + "".join(rng.choice(string.digits) for _ in range(9)),
        "city": lambda: rng.choice(["Warri","Lagos","Abuja","Port Harcourt","Ibadan","Kano","Enugu","Benin City","Uyo","Jos"]),
        "company": lambda: rng.choice(["Sahel","Naija","Lagoon","Savanna","Delta","Arewa","Oodua","Nile"]) + " " + rng.choice(["Labs","Systems","Ventures","Technologies","Holdings"]),
        "sentence": lambda words=8: " ".join(rng.choice(["the","quick","bright","steady","bold","calm","swift","proud","wise","keen","river","market","signal","garden","harbour","circuit"]) for _ in range(int(words))).capitalize() + ".",
        "uuid": lambda: str(uuid.UUID(int=rng.getrandbits(128), version=4)),
        "boolean": lambda: rng.random() < 0.5,
        "integer": lambda a=0, b=100: rng.randint(int(a), int(b)),
    }

def _retry(i):
    def retry(fn, attempts=3, delay=0):
        last = None
        for attempt in range(int(attempts)):
            try: return _call(i, fn, [])
            except Exception as e:
                last = e
                if delay: i.gov.sleep(delay * (2 ** attempt))
        raise XvnError(f"retry failed after {attempts} attempts: {last}")
    return {"retry": retry,
            "backoff_delays": lambda attempts, base=0.5: [base * 2 ** k for k in range(int(attempts))]}

def _rate_limit(i):
    def new(limit, window_seconds=60):
        return {"limit": int(limit), "window": float(window_seconds), "hits": []}
    def allow(bucket, now=None):
        now = now if now is not None else time.time()
        bucket["hits"] = [t for t in bucket["hits"] if now - t < bucket["window"]]
        if len(bucket["hits"]) >= bucket["limit"]: return False
        bucket["hits"].append(now)
        return True
    return {"new": new, "allow": allow,
            "remaining": lambda bucket, now=None: max(0, bucket["limit"] - len([t for t in bucket["hits"] if (now or time.time()) - t < bucket["window"]])),
            "reset": lambda bucket: (bucket["hits"].clear(), True)[1]}

def _pagination(i):
    def page(items, page_number=1, per_page=10):
        total = len(items); pages = max(1, math.ceil(total / per_page))
        start = (int(page_number) - 1) * int(per_page)
        return {"items": items[start:start + int(per_page)], "page": int(page_number),
                "per_page": int(per_page), "total": total, "pages": pages,
                "has_next": page_number < pages, "has_prev": page_number > 1}
    return {"page": page,
            "page_count": lambda total, per_page: max(1, math.ceil(total / per_page)),
            "offset": lambda page_number, per_page: (int(page_number) - 1) * int(per_page),
            "slice": lambda items, offset, limit: items[int(offset):int(offset) + int(limit)]}

def _schema(i):
    def validate(data, spec):
        errors = []
        for field, rule in spec.items():
            value = data.get(field)
            if rule.get("required") and value is None:
                errors.append(f"{field} is required"); continue
            if value is None: continue
            kind = rule.get("type")
            kinds = {"string": str, "number": (int, float), "list": list, "map": dict, "bool": bool}
            if kind and not isinstance(value, kinds[kind]) or (kind == "number" and isinstance(value, bool)):
                errors.append(f"{field} must be {kind}")
            if "min" in rule and isinstance(value, (int, float)) and value < rule["min"]:
                errors.append(f"{field} below min {rule['min']}")
            if "max" in rule and isinstance(value, (int, float)) and value > rule["max"]:
                errors.append(f"{field} above max {rule['max']}")
            if "min_length" in rule and hasattr(value, "__len__") and len(value) < rule["min_length"]:
                errors.append(f"{field} too short")
        return {"valid": not errors, "errors": errors}
    return {"validate": validate,
            "is_valid": lambda data, spec: validate(data, spec)["valid"]}

def _feature_flags(i):
    return {
        "new": lambda flags=None: dict(flags or {}),
        "enable": lambda flags, name: (flags.__setitem__(name, True), flags)[1],
        "disable": lambda flags, name: (flags.__setitem__(name, False), flags)[1],
        "is_enabled": lambda flags, name, default=False: bool(flags.get(name, default)),
        "rollout": lambda name, user_id, percent: (int(hashlib.sha256(f"{name}:{user_id}".encode()).hexdigest()[:8], 16) % 100) < percent,
        "enabled_list": lambda flags: sorted(k for k, v in flags.items() if v),
    }

def _circuit_breaker(i):
    def new(threshold=5, reset_seconds=30):
        return {"threshold": int(threshold), "reset": float(reset_seconds), "failures": 0, "opened_at": None}
    def call(breaker, fn):
        now = time.time()
        if breaker["opened_at"] is not None and now - breaker["opened_at"] < breaker["reset"]:
            raise XvnError("circuit breaker open")
        try:
            result = _call(i, fn, [])
            breaker["failures"] = 0; breaker["opened_at"] = None
            return result
        except Exception:
            breaker["failures"] += 1
            if breaker["failures"] >= breaker["threshold"]: breaker["opened_at"] = now
            raise
    return {"new": new, "call": call,
            "state": lambda b: "open" if b["opened_at"] is not None else "closed",
            "reset": lambda b: (b.update(failures=0, opened_at=None), True)[1]}

def _memoize(i):
    def wrap(fn):
        cache = {}
        def wrapped(*args):
            key = _json.dumps([stringify(a) for a in args])
            if key not in cache: cache[key] = _call(i, fn, list(args))
            return cache[key]
        wrapped._cache = cache
        return wrapped
    return {"wrap": wrap,
            "cache_size": lambda fn: len(getattr(fn, "_cache", {})),
            "clear": lambda fn: (getattr(fn, "_cache", {}).clear(), True)[1]}

def _events(i):
    def new(): return {}
    def on(bus, event, fn):
        bus.setdefault(event, []).append(fn); return bus
    def emit(bus, event, payload=None):
        return [_call(i, fn, [payload]) for fn in bus.get(event, [])]
    return {"new": new, "on": on, "emit": emit,
            "off": lambda bus, event: (bus.pop(event, None), bus)[1],
            "listeners": lambda bus, event: len(bus.get(event, []))}

def _state_machine(i):
    return {
        "new": lambda initial, transitions: {"state": initial, "transitions": transitions},
        "can": lambda machine, event: event in machine["transitions"].get(machine["state"], {}),
        "send": lambda machine, event: _sm_send(machine, event),
        "state": lambda machine: machine["state"],
        "events": lambda machine: sorted(machine["transitions"].get(machine["state"], {})),
    }
def _sm_send(machine, event):
    nxt = machine["transitions"].get(machine["state"], {}).get(event)
    if nxt is None: raise XvnError(f"no transition '{event}' from '{machine['state']}'")
    machine["state"] = nxt
    return nxt

def _template(i):
    def render(text, values):
        def sub(m):
            key = m.group(1).strip()
            return stringify(_get_path(values, key, ""))
        return re.sub(r"\{\{\s*([\w.]+)\s*\}\}", sub, str(text))
    return {"render": render,
            "placeholders": lambda text: re.findall(r"\{\{\s*([\w.]+)\s*\}\}", str(text)),
            "render_dollar": lambda text, values: string.Template(str(text)).safe_substitute({k: stringify(v) for k, v in values.items()})}

def _cli_args(i):
    def parse(args):
        out = {"_": []}; k = 0
        while k < len(args):
            arg = str(args[k])
            if arg.startswith("--") and "=" in arg:
                key, value = arg[2:].split("=", 1); out[key] = value
            elif arg.startswith("--"):
                if k + 1 < len(args) and not str(args[k + 1]).startswith("--"):
                    out[arg[2:]] = args[k + 1]; k += 1
                else: out[arg[2:]] = True
            elif arg.startswith("-") and len(arg) > 1:
                for ch in arg[1:]: out[ch] = True
            else: out["_"].append(arg)
            k += 1
        return out
    return {"parse": parse,
            "has_flag": lambda args, name: name in parse(args),
            "get": lambda args, name, default=None: parse(args).get(name, default)}

def _progress(i):
    return {
        "bar": lambda done, total, width=20: "[" + "#" * int(width * done / total if total else width) +
               "-" * (int(width) - int(width * done / total if total else width)) + f"] {done}/{total}",
        "percent": lambda done, total: done / total * 100 if total else 100,
        "spinner_frame": lambda tick: "|/-\\"[int(tick) % 4],
        "eta_seconds": lambda done, total, elapsed: elapsed / done * (total - done) if done else None,
    }

def _glob_match(i):
    import fnmatch
    return {
        "match": lambda pattern, name: fnmatch.fnmatch(str(name), str(pattern)),
        "filter": lambda pattern, names: [n for n in names if fnmatch.fnmatch(str(n), str(pattern))],
        "translate": lambda pattern: fnmatch.translate(str(pattern)),
    }

def _ascii_art(i):
    def banner(text):
        line = "=" * (len(str(text)) + 4)
        return f"{line}\n| {text} |\n{line}"
    return {"banner": banner,
            "box": lambda text: "+" + "-" * (len(str(text)) + 2) + f"+\n| {text} |\n+" + "-" * (len(str(text)) + 2) + "+",
            "underline": lambda text, ch="=": str(text) + "\n" + ch * len(str(text)),
            "table": _table_markdown}

for _n, _d, _f in [
    ("assertions", "assert_true/equal/contains/close/raises helpers", _assertions),
    ("testing", "Tiny test runner returning pass/fail reports", _testing),
    ("benchmarking", "Time a function over N runs or once with result", _benchmarking),
    ("diff", "Unified diffs, similarity ratio and changed-line counts", _diff),
    ("faker", "Fake Nigerian names, emails, phones, cities and sentences", _faker),
    ("retry", "Retry with exponential backoff delays", _retry),
    ("rate_limit", "Sliding-window rate limiter bucket", _rate_limit),
    ("pagination", "Page slicing with total/pages/has_next metadata", _pagination),
    ("schema", "Validate maps against type/required/min/max rules", _schema),
    ("feature_flags", "Feature toggles and deterministic percentage rollout", _feature_flags),
    ("circuit_breaker", "Circuit breaker that opens after repeated failures", _circuit_breaker),
    ("memoize", "Memoise a function by its arguments", _memoize),
    ("events", "Simple event bus: on/emit/off/listeners", _events),
    ("state_machine", "Finite state machine with guarded transitions", _state_machine),
    ("template", "Render {{placeholder}} templates from maps", _template),
    ("cli_args", "Parse --flag=value, --flag value and short flags", _cli_args),
    ("progress", "Progress bars, percent, spinner frames and ETA", _progress),
    ("glob_match", "Shell-style glob pattern matching and filtering", _glob_match),
    ("ascii_art", "Banners, boxes, underlines and Markdown tables", _ascii_art),
]:
    _reg(_n, "Developer tools", _d, True, _f)

# ------------------------------------------------------------------ misc ----
def _astronomy(i):
    return {
        "light_years_to_km": lambda ly: ly * 9.4607e12,
        "km_to_light_years": lambda km: km / 9.4607e12,
        "au_to_km": lambda au: au * 149_597_870.7,
        "moon_phase_name": lambda age_days: ["New Moon","Waxing Crescent","First Quarter","Waxing Gibbous",
                                             "Full Moon","Waning Gibbous","Last Quarter","Waning Crescent"][int(age_days / 29.53 * 8) % 8],
        "moon_age_days": lambda ts=None: ((ts if ts is not None else time.time()) / 86400 - 10962.5) % 29.53,
        "escape_velocity_kmh": lambda mass_kg, radius_m: math.sqrt(2 * 6.674e-11 * mass_kg / radius_m) * 3.6,
        "planets": lambda: ["Mercury","Venus","Earth","Mars","Jupiter","Saturn","Uranus","Neptune"],
    }

def _weather(i):
    return {
        "heat_index_c": _heat_index,
        "wind_chill_c": lambda temp_c, wind_kmh: 13.12 + 0.6215 * temp_c - 11.37 * wind_kmh ** 0.16 + 0.3965 * temp_c * wind_kmh ** 0.16,
        "dew_point_c": lambda temp_c, humidity_pct: temp_c - (100 - humidity_pct) / 5,
        "beaufort": lambda wind_kmh: min(12, int((wind_kmh / 3.01) ** (2 / 3))) if wind_kmh else 0,
        "rain_category": lambda mm_per_hour: "none" if mm_per_hour == 0 else "light" if mm_per_hour < 2.5 else "moderate" if mm_per_hour < 10 else "heavy",
        "uv_category": lambda uv: "low" if uv < 3 else "moderate" if uv < 6 else "high" if uv < 8 else "very high" if uv < 11 else "extreme",
    }
def _heat_index(temp_c, humidity_pct):
    t, r = temp_c * 9 / 5 + 32, humidity_pct
    hi = (-42.379 + 2.04901523 * t + 10.14333127 * r - 0.22475541 * t * r - 0.00683783 * t * t
          - 0.05481717 * r * r + 0.00122874 * t * t * r + 0.00085282 * t * r * r - 0.00000199 * t * t * r * r)
    return (hi - 32) * 5 / 9

def _currency(i):
    symbols = {"NGN": "₦", "USD": "$", "EUR": "€", "GBP": "£", "GHS": "₵", "KES": "KSh", "ZAR": "R", "JPY": "¥"}
    return {
        "symbol": lambda code: symbols.get(str(code).upper()),
        "format": lambda amount, code="NGN": f"{symbols.get(str(code).upper(), str(code).upper() + ' ')}{amount:,.2f}",
        "convert": lambda amount, rate: amount * rate,
        "convert_via_usd": lambda amount, from_per_usd, to_per_usd: amount / from_per_usd * to_per_usd,
        "codes": lambda: sorted(symbols),
        "round_to_cash": lambda amount, denomination=50: round(amount / denomination) * denomination,
    }

def _email_tools(i):
    parse = lambda s: str(s).rsplit("@", 1) if "@" in str(s) else [str(s), ""]
    return {
        "is_valid": lambda s: _validation(i)["email"](s),
        "local_part": lambda s: parse(s)[0],
        "domain": lambda s: parse(s)[1].lower(),
        "normalize": lambda s: str(s).strip().lower(),
        "mask": lambda s: (parse(s)[0][:2] + "***@" + parse(s)[1]) if "@" in str(s) else "***",
        "plus_address": lambda s, tag: f"{parse(s)[0]}+{tag}@{parse(s)[1]}",
        "strip_plus_tag": lambda s: parse(s)[0].split("+")[0] + "@" + parse(s)[1],
        "mailto": lambda s, subject="": "mailto:" + str(s) + (("?subject=" + urllib.parse.quote(subject)) if subject else ""),
    }

def _name_tools(i):
    return {
        "initials": lambda s: "".join(w[0].upper() for w in str(s).split() if w),
        "first_name": lambda s: str(s).split()[0] if str(s).split() else "",
        "last_name": lambda s: str(s).split()[-1] if str(s).split() else "",
        "title_case": lambda s: str(s).title(),
        "sort_key": lambda s: str(s).split()[-1].lower() + " " + str(s).lower(),
        "greeting": lambda s, hour=None: f"{'Good morning' if (hour if hour is not None else datetime.now().hour) < 12 else 'Good afternoon' if (hour if hour is not None else datetime.now().hour) < 17 else 'Good evening'}, {str(s).split()[0]}",
        "username_from": lambda s: re.sub(r"[^a-z0-9]+", ".", str(s).lower()).strip("."),
    }

def _zodiac(i):
    signs = [((1, 20), "Capricorn"), ((2, 19), "Aquarius"), ((3, 21), "Pisces"), ((4, 20), "Aries"),
             ((5, 21), "Taurus"), ((6, 21), "Gemini"), ((7, 23), "Cancer"), ((8, 23), "Leo"),
             ((9, 23), "Virgo"), ((10, 23), "Libra"), ((11, 22), "Scorpio"), ((12, 22), "Sagittarius"),
             ((12, 32), "Capricorn")]
    def sign(month, day):
        for (m, d), name in signs:
            if (month, day) < (m, d): return name
    animals = ["Rat","Ox","Tiger","Rabbit","Dragon","Snake","Horse","Goat","Monkey","Rooster","Dog","Pig"]
    return {
        "sign": sign,
        "from_date": lambda s: sign(date.fromisoformat(str(s)).month, date.fromisoformat(str(s)).day),
        "chinese_animal": lambda year: animals[(int(year) - 4) % 12],
        "element": lambda s: {"Aries":"fire","Leo":"fire","Sagittarius":"fire","Taurus":"earth","Virgo":"earth",
                              "Capricorn":"earth","Gemini":"air","Libra":"air","Aquarius":"air",
                              "Cancer":"water","Scorpio":"water","Pisces":"water"}.get(str(s).title()),
    }

def _blood(i):
    can_donate = {"O-": ["O-","O+","A-","A+","B-","B+","AB-","AB+"], "O+": ["O+","A+","B+","AB+"],
                  "A-": ["A-","A+","AB-","AB+"], "A+": ["A+","AB+"], "B-": ["B-","B+","AB-","AB+"],
                  "B+": ["B+","AB+"], "AB-": ["AB-","AB+"], "AB+": ["AB+"]}
    return {
        "can_donate_to": lambda donor: can_donate.get(str(donor).upper(), []),
        "can_receive_from": lambda recipient: [d for d, rs in can_donate.items() if str(recipient).upper() in rs],
        "is_universal_donor": lambda t: str(t).upper() == "O-",
        "is_universal_recipient": lambda t: str(t).upper() == "AB+",
        "types": lambda: sorted(can_donate),
    }

def _sizes(i):
    return {
        "shoe_eu_to_us_men": lambda eu: eu - 33,
        "shoe_us_men_to_eu": lambda us: us + 33,
        "shoe_eu_to_uk": lambda eu: eu - 33.5,
        "shoe_uk_to_eu": lambda uk: uk + 33.5,
        "cm_to_shoe_eu": lambda cm: round((cm + 1.5) * 1.5),
        "clothing_from_chest_cm": lambda cm: "S" if cm < 92 else "M" if cm < 100 else "L" if cm < 108 else "XL" if cm < 116 else "XXL",
    }

def _barcode(i):
    return {
        "ean13_check_digit": lambda s: (10 - sum(int(c) * (1 if k % 2 == 0 else 3) for k, c in enumerate(re.sub(r"\D", "", str(s))[:12])) % 10) % 10,
        "ean13_valid": _ean13_valid,
        "upc_valid": lambda s: len(re.sub(r"\D", "", str(s))) == 12 and _ean13_valid("0" + re.sub(r"\D", "", str(s))),
        "isbn13_valid": _isbn13_valid,
        "isbn10_valid": _isbn10_valid,
        "credit_card_valid": lambda s: _luhn_valid(s),
        "card_brand": lambda s: _card_brand(s),
    }
def _card_brand(s):
    d = re.sub(r"\D", "", str(s))
    if d.startswith("4"): return "Visa"
    if re.match(r"5[1-5]|2[2-7]", d): return "Mastercard"
    if re.match(r"3[47]", d): return "Amex"
    if d.startswith(("5060", "6500")): return "Verve"
    return "unknown"

def _emoji(i):
    table = {"smile": "😀", "laugh": "😂", "heart": "❤️", "fire": "🔥", "check": "✅",
             "cross": "❌", "star": "⭐", "rocket": "🚀", "money": "💰", "music": "🎵",
             "wave": "👋", "pray": "🙏", "think": "🤔", "eyes": "👀", "party": "🎉"}
    return {
        "get": lambda name: table.get(str(name).lower()),
        "names": lambda: sorted(table),
        "replace_shortcodes": lambda s: re.sub(r":(\w+):", lambda m: table.get(m.group(1).lower(), m.group(0)), str(s)),
        "count": lambda s: sum(1 for c in str(s) if ord(c) > 0x2500),
        "strip": lambda s: "".join(c for c in str(s) if ord(c) < 0x2500),
    }

for _n, _d, _f in [
    ("astronomy", "Light-years, AU, moon phase and escape velocity", _astronomy),
    ("weather", "Heat index, wind chill, dew point, Beaufort and UV bands", _weather),
    ("currency", "Currency symbols, formatting and conversion helpers", _currency),
    ("email_tools", "Email parse, mask, plus-addressing and mailto links", _email_tools),
    ("name_tools", "Initials, first/last name, greetings and usernames", _name_tools),
    ("zodiac", "Star sign, element and Chinese zodiac animal", _zodiac),
    ("blood", "Blood-type donor/recipient compatibility", _blood),
    ("sizes", "Shoe size conversions and clothing size from chest", _sizes),
    ("barcode", "EAN/UPC/ISBN check digits and card brand detection", _barcode),
    ("emoji", "Emoji shortcodes, counting and stripping", _emoji),
]:
    _reg(_n, "Science & life", _d, True, _f)

# --------------------------------------------------------------- registry ----
# Modules that already existed before this expansion (stdlib.py /
# stdlib_ext.py / bundled .xvn library), for a complete catalogue.
EXISTING_MODULES = {
    "math": ("Core", "Pi, e, sqrt, trig, log, pow and rounding"),
    "json": ("Core", "JSON parse and stringify"),
    "time": ("Core", "Current time and sleep"),
    "random": ("Core", "Random int/float/choice with seeding"),
    "string": ("Core", "Upper/lower/trim/split/join/contains/replace"),
    "fs": ("Core", "Read/write/exists for text files"),
    "file": ("Core", "Alias of fs: read/write/exists"),
    "http": ("Core", "Simple HTTP GET returning body text"),
    "crypto": ("Core", "Hashes, HMAC, base64/hex, random bytes, PBKDF2"),
    "bytes": ("Core", "Bytes from/to string, hex, slice and concat"),
    "struct": ("Core", "Binary pack/unpack with format strings"),
    "regex": ("Core", "Regex test/search/groups/findall/replace/split"),
    "csv": ("Core", "CSV parse, parse-to-maps and stringify"),
    "dns": ("Core", "DNS lookup, resolve and reverse lookup"),
    "net": ("Core", "Sockets, HTTP client/server and port checks"),
    "os": ("Core", "Args, env, cwd, listdir, mkdir, exec, platform"),
    "sys": ("Core", "Argv, exit, platform and version"),
    "thread": ("Core", "Spawn/join threads and parallel_map"),
    "sqlite": ("Core", "SQLite open/execute/query"),
    "pentest": ("Security", "Security assessment tools written in Xvn (authorized only)"),
}

SANDBOX_SAFE = {name for name, (_, _, safe, _) in REGISTRY.items() if safe}

def lib_module(name, interp):
    """Return a Namespace for a library module, or None if unknown.
    Sandbox mode only allows sandbox-safe (pure) modules."""
    entry = REGISTRY.get(name)
    if entry is None:
        return None
    category, description, safe, factory = entry
    if getattr(interp, "sandbox", False) and not safe:
        return None
    values = factory(interp)
    values.setdefault("doc", description)
    return Namespace(name, values)

def catalogue():
    """[(name, category, description, sandbox_safe)] for every module."""
    rows = [(name, cat, desc, name in
             {"math", "json", "time", "random", "string", "crypto", "bytes", "struct", "regex", "csv"})
            for name, (cat, desc) in EXISTING_MODULES.items()]
    rows += [(name, cat, desc, safe) for name, (cat, desc, safe, _) in REGISTRY.items()]
    return sorted(rows)

def _stdlib_meta(i):
    rows = catalogue()
    return {
        "list": lambda: [name for name, _, _, _ in rows],
        "count": lambda: len(rows),
        "categories": lambda: sorted({cat for _, cat, _, _ in rows}),
        "by_category": lambda cat: [name for name, c, _, _ in rows if c.lower() == str(cat).lower()],
        "describe": lambda name: next((desc for n, _, desc, _ in rows if n == name), None),
        "search": lambda term: [name for name, cat, desc, _ in rows
                                if str(term).lower() in name or str(term).lower() in desc.lower()],
        "catalogue": lambda: [{"name": n, "category": c, "description": d, "sandbox_safe": s}
                              for n, c, d, s in rows],
        "sandbox_safe": lambda: sorted(name for name, _, _, safe in rows if safe),
    }
_reg("stdlib", "Core", "Catalogue of every module: list, count, describe, search", True, _stdlib_meta)
