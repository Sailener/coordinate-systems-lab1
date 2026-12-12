import dataclasses
import math
import random
import unittest

from coordinates import (
    CartesianPoint2D, CartesianPoint3D, PolarPoint, SphericalPoint,
    distance_cartesian_2d, distance_cartesian_3d, distance_polar,
    distance_spherical_arc, distance_spherical_chord,
)


class CoordinateTests(unittest.TestCase):
    def test_all_models_are_immutable(self):
        for point in (CartesianPoint2D(1, 2), PolarPoint(1, 2),
                      CartesianPoint3D(1, 2, 3), SphericalPoint(1, 2, 3)):
            field = dataclasses.fields(point)[0].name
            with self.subTest(model=type(point).__name__):
                with self.assertRaises(dataclasses.FrozenInstanceError):
                    setattr(point, field, 99)
                with self.assertRaises(dataclasses.FrozenInstanceError):
                    delattr(point, field)

    def test_round_trip_all_quadrants_and_axes(self):
        for x, y in ((3, 4), (-3, 4), (-3, -4), (3, -4),
                     (0, 1), (0, -1), (1, 0), (-1, 0), (0, 0)):
            original = CartesianPoint2D(x, y)
            polar = PolarPoint.fromCartesian(original)
            restored = CartesianPoint2D.fromPolar(polar)
            with self.subTest(x=x, y=y):
                self.assertLess(distance_cartesian_2d(original, restored), 1e-12)
                self.assertGreaterEqual(polar.angle, -math.pi)
                self.assertLess(polar.angle, math.pi)

    def test_random_2d_round_trips(self):
        rng = random.Random(12)
        for _ in range(500):
            original = CartesianPoint2D(rng.uniform(-1000, 1000), rng.uniform(-1000, 1000))
            restored = CartesianPoint2D.fromPolar(PolarPoint.fromCartesian(original))
            self.assertLess(distance_cartesian_2d(original, restored), 1e-9)

    def test_3d_round_trips_octants_and_axes(self):
        points = [(x, y, z) for x in (-3, 3) for y in (-4, 4) for z in (-5, 5)]
        points += [(0, 0, 0), (0, 0, 5), (0, 0, -5), (0, 5, 0), (-5, 0, 0)]
        for coordinates in points:
            original = CartesianPoint3D(*coordinates)
            restored = CartesianPoint3D.fromSpherical(SphericalPoint.fromCartesian(original))
            with self.subTest(point=coordinates):
                self.assertLess(distance_cartesian_3d(original, restored), 1e-12)

    def test_random_3d_round_trips(self):
        rng = random.Random(13)
        for _ in range(500):
            original = CartesianPoint3D(*(rng.uniform(-1000, 1000) for _ in range(3)))
            restored = CartesianPoint3D.fromSpherical(SphericalPoint.fromCartesian(original))
            self.assertLess(distance_cartesian_3d(original, restored), 1e-9)

    def test_origin_has_canonical_angles(self):
        self.assertEqual(PolarPoint(0, 2).angle, 0)
        self.assertEqual(SphericalPoint(0, 2, 1), SphericalPoint(0, 0, 0))
        self.assertEqual(SphericalPoint.fromCartesian(CartesianPoint3D(0, 0, 0)),
                         SphericalPoint(0, 0, 0))

    def test_poles_have_canonical_azimuth(self):
        self.assertEqual(SphericalPoint(2, 1, 0).azimuth, 0)
        self.assertEqual(SphericalPoint(2, 1, math.pi).azimuth, 0)

    def test_invalid_radii_and_angles(self):
        for value in (-1, math.inf, math.nan):
            with self.assertRaises(ValueError):
                PolarPoint(value, 0)
            with self.assertRaises(ValueError):
                SphericalPoint(value, 0, 0)
        for angle in (-0.01, math.pi + 0.01, math.inf, math.nan):
            with self.assertRaises(ValueError):
                SphericalPoint(1, 0, angle)

    def test_non_numeric_and_non_finite_coordinates(self):
        for factory in (lambda: CartesianPoint2D(math.nan, 0),
                        lambda: CartesianPoint3D(0, math.inf, 0),
                        lambda: PolarPoint(1, math.inf)):
            with self.assertRaises(ValueError):
                factory()
        for value in ("1", True, 1j):
            with self.assertRaises(TypeError):
                CartesianPoint2D(value, 0)

    def test_known_cartesian_distances(self):
        self.assertEqual(distance_cartesian_2d(CartesianPoint2D(0, 0), CartesianPoint2D(3, 4)), 5)
        self.assertEqual(distance_cartesian_3d(CartesianPoint3D(0, 0, 0), CartesianPoint3D(2, 3, 6)), 7)

    def test_polar_matches_independent_math_dist(self):
        rng = random.Random(14)
        for _ in range(500):
            a, b = [PolarPoint(rng.uniform(0, 1000), rng.uniform(-math.pi, math.pi))
                    for _ in range(2)]
            expected = math.dist((a.radius * math.cos(a.angle), a.radius * math.sin(a.angle)),
                                 (b.radius * math.cos(b.angle), b.radius * math.sin(b.angle)))
            self.assertAlmostEqual(distance_polar(a, b), expected, delta=1e-9)

    def test_chord_matches_independent_math_dist_with_different_radii(self):
        rng = random.Random(15)
        for _ in range(500):
            a, b = [SphericalPoint(rng.uniform(0, 1000), rng.uniform(-math.pi, math.pi),
                                   rng.uniform(0, math.pi)) for _ in range(2)]
            def vector(p):
                return (p.radius * math.sin(p.polarAngle) * math.cos(p.azimuth),
                        p.radius * math.sin(p.polarAngle) * math.sin(p.azimuth),
                        p.radius * math.cos(p.polarAngle))
            self.assertAlmostEqual(distance_spherical_chord(a, b), math.dist(vector(a), vector(b)),
                                   delta=1e-9)

    def test_known_chord_and_arc(self):
        a = SphericalPoint(10, 0, math.pi / 2)
        b = SphericalPoint(10, math.pi / 2, math.pi / 2)
        self.assertAlmostEqual(distance_spherical_chord(a, b), math.sqrt(200))
        self.assertAlmostEqual(distance_spherical_arc(a, b), 5 * math.pi)
        opposite = SphericalPoint(10, math.pi, math.pi / 2)
        self.assertAlmostEqual(distance_spherical_chord(a, opposite), 20)
        self.assertAlmostEqual(distance_spherical_arc(a, opposite), 10 * math.pi)

    def test_small_separation_does_not_collapse_to_zero(self):
        self.assertAlmostEqual(distance_polar(PolarPoint(1, 0), PolarPoint(1, 1e-12)),
                               1e-12, delta=1e-24)
        a, b = SphericalPoint(1, 0, 1), SphericalPoint(1, 1e-12, 1)
        expected = 1e-12 * math.sin(1)
        self.assertAlmostEqual(distance_spherical_chord(a, b), expected, delta=1e-24)
        self.assertAlmostEqual(distance_spherical_arc(a, b), expected, delta=1e-24)

    def test_identical_and_zero_points(self):
        for radius in (0, 1, 1000):
            a = SphericalPoint(radius, 1, 2)
            self.assertEqual(distance_spherical_chord(a, a), 0)
            self.assertEqual(distance_spherical_arc(a, a), 0)
            b = PolarPoint(radius, 1)
            self.assertEqual(distance_polar(b, b), 0)

    def test_arc_requires_same_radius(self):
        with self.assertRaises(ValueError):
            distance_spherical_arc(SphericalPoint(1, 0, 1), SphericalPoint(2, 0, 1))

    def test_arc_chord_relation_and_symmetry(self):
        rng = random.Random(16)
        for _ in range(250):
            radius = rng.uniform(1, 1000)
            a, b = [SphericalPoint(radius, rng.uniform(-math.pi, math.pi),
                                   rng.uniform(0, math.pi)) for _ in range(2)]
            chord = distance_spherical_chord(a, b)
            arc = distance_spherical_arc(a, b)
            self.assertLessEqual(chord, arc + 1e-9)
            self.assertAlmostEqual(chord, 2 * radius * math.sin(arc / (2 * radius)), delta=1e-9)
            self.assertAlmostEqual(arc, distance_spherical_arc(b, a), delta=1e-9)


if __name__ == "__main__":
    unittest.main()
