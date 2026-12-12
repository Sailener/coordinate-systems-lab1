"""Імутабельні моделі точок і відстані. Усі кути задані в радіанах."""

from __future__ import annotations

from dataclasses import dataclass
import math
from numbers import Real


def _finite(value: Real, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise TypeError(f"{name} must be a real number")
    try:
        value = float(value)
    except OverflowError as error:
        raise ValueError(f"{name} must fit in a finite float") from error
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite")
    return value


def _radius(value: Real) -> float:
    value = _finite(value, "radius")
    if value < 0:
        raise ValueError("radius must be non-negative")
    return value


def _angle(value: Real, name: str) -> float:
    """Канонічний азимут у межах [-pi, pi)."""
    value = math.remainder(_finite(value, name), math.tau)
    return -math.pi if value == math.pi else value


@dataclass(frozen=True, slots=True)
class CartesianPoint2D:
    x: float
    y: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "x", _finite(self.x, "x"))
        object.__setattr__(self, "y", _finite(self.y, "y"))

    @staticmethod
    def fromPolar(p: PolarPoint) -> CartesianPoint2D:
        return CartesianPoint2D(p.radius * math.cos(p.angle),
                                p.radius * math.sin(p.angle))


@dataclass(frozen=True, slots=True)
class PolarPoint:
    radius: float
    angle: float

    def __post_init__(self) -> None:
        radius = _radius(self.radius)
        angle = _angle(self.angle, "angle")
        object.__setattr__(self, "radius", radius)
        object.__setattr__(self, "angle", angle if radius else 0.0)

    @staticmethod
    def fromCartesian(p: CartesianPoint2D) -> PolarPoint:
        return PolarPoint(math.hypot(p.x, p.y), math.atan2(p.y, p.x))


@dataclass(frozen=True, slots=True)
class CartesianPoint3D:
    x: float
    y: float
    z: float

    def __post_init__(self) -> None:
        for name in ("x", "y", "z"):
            object.__setattr__(self, name, _finite(getattr(self, name), name))

    @staticmethod
    def fromSpherical(p: SphericalPoint) -> CartesianPoint3D:
        horizontal = p.radius * math.sin(p.polarAngle)
        return CartesianPoint3D(horizontal * math.cos(p.azimuth),
                                horizontal * math.sin(p.azimuth),
                                p.radius * math.cos(p.polarAngle))


@dataclass(frozen=True, slots=True)
class SphericalPoint:
    radius: float
    azimuth: float
    polarAngle: float

    def __post_init__(self) -> None:
        radius = _radius(self.radius)
        azimuth = _angle(self.azimuth, "azimuth")
        polar = _finite(self.polarAngle, "polarAngle")
        if not 0 <= polar <= math.pi:
            raise ValueError("polarAngle must be in [0, pi]")
        if radius == 0:
            azimuth, polar = 0.0, 0.0
        elif polar in (0.0, math.pi):
            azimuth = 0.0  # На осі Z азимут не визначений.
        object.__setattr__(self, "radius", radius)
        object.__setattr__(self, "azimuth", azimuth)
        object.__setattr__(self, "polarAngle", polar)

    @staticmethod
    def fromCartesian(p: CartesianPoint3D) -> SphericalPoint:
        horizontal = math.hypot(p.x, p.y)
        return SphericalPoint(
            math.hypot(p.x, p.y, p.z),
            math.atan2(p.y, p.x) if horizontal else 0.0,
            math.atan2(horizontal, p.z),
        )


def distance_cartesian_2d(a: CartesianPoint2D, b: CartesianPoint2D) -> float:
    return math.hypot(b.x - a.x, b.y - a.y)


def distance_polar(a: PolarPoint, b: PolarPoint) -> float:
    # Теорема косинусів: 1 - cos(delta) = 2 sin²(delta/2).
    # hypot обчислює sqrt((r1-r2)² + 4r1r2 sin²(delta/2)).
    angular = (2 * math.sqrt(a.radius) * math.sqrt(b.radius)
               * math.sin((b.angle - a.angle) / 2))
    return math.hypot(b.radius - a.radius, angular)


def distance_cartesian_3d(a: CartesianPoint3D, b: CartesianPoint3D) -> float:
    return math.hypot(b.x - a.x, b.y - a.y, b.z - a.z)


def _half_central_angle(a: SphericalPoint, b: SphericalPoint) -> float:
    """sin(gamma/2): гаверсинус для полярного кута від осі Z."""
    meridian = math.sin((b.polarAngle - a.polarAngle) / 2)
    parallel = (math.sqrt(max(0.0, math.sin(a.polarAngle)))
                * math.sqrt(max(0.0, math.sin(b.polarAngle)))
                * math.sin((b.azimuth - a.azimuth) / 2))
    return min(1.0, math.hypot(meridian, parallel))


def distance_spherical_chord(a: SphericalPoint, b: SphericalPoint) -> float:
    # Еквівалент sqrt(r1²+r2²-2r1r2 cos(gamma)); радіуси можуть різнитися.
    angular = (2 * math.sqrt(a.radius) * math.sqrt(b.radius)
               * _half_central_angle(a, b))
    return math.hypot(b.radius - a.radius, angular)


def distance_spherical_arc(a: SphericalPoint, b: SphericalPoint) -> float:
    if a.radius != b.radius:
        raise ValueError("arc distance requires exactly equal radii")
    half = _half_central_angle(a, b)
    # 2 asin(sin(gamma/2)) = gamma для найкоротшої дуги, 0 <= gamma <= pi.
    return a.radius * (2 * math.asin(half))
