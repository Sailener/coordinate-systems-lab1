"""Виконувані приклади для протоколу лабораторної роботи."""

from dataclasses import FrozenInstanceError
import math

from coordinates import (
    CartesianPoint2D, CartesianPoint3D, PolarPoint, SphericalPoint,
    distance_cartesian_2d, distance_cartesian_3d, distance_polar,
    distance_spherical_arc, distance_spherical_chord,
)


def run_demo() -> None:
    print("LAB 1 - Coordinate system models")
    print("All angles are in radians. Absolute tolerance: 1e-9.")
    print("\n2D: Cartesian -> Polar -> Cartesian")
    for x, y in ((3, 4), (-3, 4), (-3, -4), (3, -4), (0, 0)):
        original = CartesianPoint2D(x, y)
        polar = PolarPoint.fromCartesian(original)
        restored = CartesianPoint2D.fromPolar(polar)
        error = distance_cartesian_2d(original, restored)
        if error > 1e-9:
            raise AssertionError(f"2D round-trip failed: {error}")
        print(f"({x:2}, {y:2}) -> r={polar.radius:.6f}, angle={polar.angle: .6f}")
        print(f"           -> ({restored.x: .6f}, {restored.y: .6f})  "
              f"error={error:.2e}  PASS")

    print("\n3D: Cartesian -> Spherical -> Cartesian")
    for x, y, z in ((3, 4, 5), (-3, 4, -5), (0, 0, 5), (0, 0, -5), (0, 0, 0)):
        original = CartesianPoint3D(x, y, z)
        spherical = SphericalPoint.fromCartesian(original)
        restored = CartesianPoint3D.fromSpherical(spherical)
        error = distance_cartesian_3d(original, restored)
        if error > 1e-9:
            raise AssertionError(f"3D round-trip failed: {error}")
        print(f"({x:2}, {y:2}, {z:2}) -> r={spherical.radius:.6f}, "
              f"az={spherical.azimuth: .6f}, polar={spherical.polarAngle:.6f}")
        print(f"               -> ({restored.x: .6f}, {restored.y: .6f}, "
              f"{restored.z: .6f})  error={error:.2e}  PASS")

    print("\nDistances")
    a2, b2 = CartesianPoint2D(0, 0), CartesianPoint2D(3, 4)
    print(f"2D Cartesian: {distance_cartesian_2d(a2, b2):.6f}")
    print(f"2D Polar:     {distance_polar(PolarPoint.fromCartesian(a2), PolarPoint.fromCartesian(b2)):.6f}")
    a3 = SphericalPoint(10, 0, math.pi / 2)
    b3 = SphericalPoint(10, math.pi / 2, math.pi / 2)
    print("3D: radius=10, central angle=pi/2")
    print(f"Spherical chord: {distance_spherical_chord(a3, b3):.6f}")
    print(f"Cartesian 3D:    {distance_cartesian_3d(CartesianPoint3D.fromSpherical(a3), CartesianPoint3D.fromSpherical(b3)):.6f}")
    print(f"Spherical arc:   {distance_spherical_arc(a3, b3):.6f}")

    print("\nImmutability")
    try:
        a2.x = 100
    except FrozenInstanceError:
        print("Changing point.x -> FrozenInstanceError  PASS")
    else:
        raise AssertionError("Point must be immutable")

    print("\nInput validation")
    for label, factory in (
        ("Negative radius", lambda: PolarPoint(-1, 0)),
        ("Invalid polar angle", lambda: SphericalPoint(1, 0, math.pi + 1)),
        ("Arc with different radii", lambda: distance_spherical_arc(a3, SphericalPoint(11, 0, 0))),
    ):
        try:
            factory()
        except ValueError:
            print(f"{label} -> ValueError  PASS")
        else:
            raise AssertionError(label)
    print("\nAll demonstration checks passed.")


if __name__ == "__main__":
    run_demo()
