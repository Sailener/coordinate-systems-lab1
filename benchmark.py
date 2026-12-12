"""Відтворювані заміри: підготовка даних поза вимірюваним циклом."""

import gc
import json
import math
from pathlib import Path
import platform
import random
from statistics import median
import sys
from time import perf_counter
from datetime import datetime, timezone

from coordinates import (
    CartesianPoint2D, CartesianPoint3D, PolarPoint, SphericalPoint,
    distance_cartesian_2d, distance_cartesian_3d, distance_polar,
    distance_spherical_arc, distance_spherical_chord,
)


def _calculate(pairs, distance):
    total = 0.0
    for first, second in pairs:
        total += distance(first, second)
    return total


def _generate_pairs(count, seed):
    rng = random.Random(seed)
    polar = [
        (PolarPoint(rng.uniform(0, 1000), rng.uniform(-math.pi, math.pi)),
         PolarPoint(rng.uniform(0, 1000), rng.uniform(-math.pi, math.pi)))
        for _ in range(count)
    ]
    cartesian2 = [(CartesianPoint2D.fromPolar(a), CartesianPoint2D.fromPolar(b))
                  for a, b in polar]
    spherical = []
    for _ in range(count):
        radius = rng.uniform(1, 1000)
        # acos(U[-1, 1]) дає рівномірні напрямки на сфері.
        first = SphericalPoint(radius, rng.uniform(-math.pi, math.pi),
                               math.acos(rng.uniform(-1, 1)))
        second = SphericalPoint(radius, rng.uniform(-math.pi, math.pi),
                                math.acos(rng.uniform(-1, 1)))
        spherical.append((first, second))
    cartesian3 = [(CartesianPoint3D.fromSpherical(a), CartesianPoint3D.fromSpherical(b))
                  for a, b in spherical]
    return polar, cartesian2, spherical, cartesian3


def _check_data(polar, cartesian2, spherical, cartesian3):
    """Повна перевірка набору до початку вимірювань."""
    error2 = error3 = 0.0
    for (a, b), (x, y) in zip(polar, cartesian2):
        direct, converted = distance_polar(a, b), distance_cartesian_2d(x, y)
        error2 = max(error2, abs(direct - converted))
        if not math.isclose(direct, converted, rel_tol=1e-10, abs_tol=1e-9):
            raise AssertionError("2D methods disagree")
    for (a, b), (x, y) in zip(spherical, cartesian3):
        chord, converted = distance_spherical_chord(a, b), distance_cartesian_3d(x, y)
        arc = distance_spherical_arc(a, b)
        error3 = max(error3, abs(chord - converted))
        if not math.isclose(chord, converted, rel_tol=1e-10, abs_tol=1e-9):
            raise AssertionError("3D chord methods disagree")
        if arc + 1e-9 < chord:
            raise AssertionError("Arc must not be shorter than chord")
    return {"max_2d_absolute_error": error2, "max_chord_absolute_error": error3}


def run_benchmark(count=100_000, repeats=7, seed=2026, output_dir="results"):
    if count < 100_000:
        raise ValueError("The assignment requires at least 100000 pairs")
    if repeats < 5:
        raise ValueError("The assignment requires at least 5 repeats")
    print(f"Preparing {count:,} pairs for each dimension (seed={seed})...")
    polar, cartesian2, spherical, cartesian3 = _generate_pairs(count, seed)
    verification = _check_data(polar, cartesian2, spherical, cartesian3)
    methods = [
        ("polar_2d", "2D Polar", polar, distance_polar),
        ("cartesian_2d", "2D Cartesian", cartesian2, distance_cartesian_2d),
        ("spherical_chord", "3D Spherical chord", spherical, distance_spherical_chord),
        ("spherical_arc", "3D Spherical arc", spherical, distance_spherical_arc),
        ("cartesian_3d", "3D Cartesian", cartesian3, distance_cartesian_3d),
    ]
    samples = {key: [] for key, *_ in methods}
    checksums = {}
    gc.collect()
    gc_enabled = gc.isenabled()
    gc.disable()
    try:
        print("Warm-up: one full untimed pass per method.")
        for _, _, pairs, distance in methods:
            _calculate(pairs, distance)
        order_rng = random.Random(seed + 1)
        for _ in range(repeats):
            order = list(methods)
            order_rng.shuffle(order)
            for key, _, pairs, distance in order:
                started = perf_counter()
                total = _calculate(pairs, distance)
                elapsed = perf_counter() - started
                samples[key].append(elapsed)
                checksums[key] = total
    finally:
        if gc_enabled:
            gc.enable()

    rows = [
        {"key": key, "method": label, "median_ms": median(samples[key]) * 1000,
         "runs_ms": [value * 1000 for value in samples[key]],
         "checksum": checksums[key]}
        for key, label, *_ in methods
    ]
    result = {
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
        "python": sys.version.split()[0], "implementation": platform.python_implementation(),
        "platform": platform.platform(), "processor": platform.processor(),
        "pairs_per_dimension": count, "repeats": repeats, "seed": seed,
        "warmup_passes": 1, "timer": "time.perf_counter", "gc_during_timing": False,
        "verification": verification, "results": rows,
    }
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "benchmark.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    table = ["| Метод | Медіана, мс | Час на пару, мкс |",
             "| --- | ---: | ---: |"]
    print(f"\nPython {result['python']} | pairs={count:,} | repeats={repeats}")
    print(f"{'Method':<24} {'Median (ms)':>12} {'Per pair (us)':>14}")
    for row in rows:
        per_pair = row["median_ms"] * 1000 / count
        print(f"{row['method']:<24} {row['median_ms']:>12.3f} {per_pair:>14.3f}")
        table.append(f"| {row['method']} | {row['median_ms']:.3f} | {per_pair:.3f} |")
    (destination / "benchmark.md").write_text("\n".join(table) + "\n", encoding="utf-8")
    print(f"\nMax 2D distance disagreement: {verification['max_2d_absolute_error']:.3e}")
    print(f"Max 3D chord disagreement:   {verification['max_chord_absolute_error']:.3e}")
    print(f"Raw measurements: {destination / 'benchmark.json'}")
    return result
