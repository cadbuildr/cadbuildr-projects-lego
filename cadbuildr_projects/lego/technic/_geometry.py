"""Sketch helpers shared by the Technic parts (internal)."""

from __future__ import annotations

import math
from typing import Iterable, List, Sequence, Tuple

from cadbuildr.foundation import Circle, CompactPolygon, Extrusion, Point, Sketch

from .constants import TECHNIC

Point2 = Tuple[float, float]


def flat(points: Iterable[Point2], scale: float = 1.0) -> List[float]:
    out: List[float] = []
    for x, y in points:
        out += [x * scale, y * scale]
    return out


def stadium(sketch: Sketch, p0: Point2, p1: Point2, radius: float) -> CompactPolygon:
    """Slot of ``radius`` between centres ``p0`` and ``p1`` (counter-clockwise,
    semicircular ends as arc bulges)."""
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy)
    if length < 1e-9:
        return CompactPolygon(
            sketch,
            coords=[x0 + radius, y0, x0 - radius, y0],
            bulges=[1.0, 1.0],
        )
    nx, ny = -dy / length * radius, dx / length * radius  # left normal
    coords = [
        x0 - nx, y0 - ny,
        x1 - nx, y1 - ny,
        x1 + nx, y1 + ny,
        x0 + nx, y0 + ny,
    ]
    return CompactPolygon(sketch, coords=coords, bulges=[0.0, 1.0, 0.0, 1.0])


def cross_shape(
    sketch: Sketch,
    centre: Point2 = (0.0, 0.0),
    tip_d: float = TECHNIC.axle_cross,
    arm: float = TECHNIC.axle_arm,
    angle: float = 0.0,
) -> CompactPolygon:
    """Axle cross (``+``) of ``tip_d`` tip to tip and ``arm`` wide arms, arm
    tips on the ``tip_d`` circle, first arm along ``angle`` (rad)."""
    r = tip_d / 2.0
    h = arm / 2.0
    xt = math.sqrt(r * r - h * h)
    tip_bulge = math.tan(2.0 * math.asin(h / r) / 4.0)
    base = [  # one arm (along +X) then the inner corner towards +Y
        ((xt, -h), tip_bulge),
        ((xt, h), 0.0),
        ((h, h), 0.0),
    ]
    coords: List[float] = []
    bulges: List[float] = []
    cx, cy = centre
    for k in range(4):
        a = angle + k * math.pi / 2.0
        c, s = math.cos(a), math.sin(a)
        for (x, y), b in base:
            coords += [cx + x * c - y * s, cy + x * s + y * c]
            bulges.append(b)
    return CompactPolygon(sketch, coords=coords, bulges=bulges)


def cut_pin_holes(
    part,
    plane_fn,
    centres: Sequence[Point2],
    z0: float,
    z1: float,
    counterbore: bool = True,
) -> None:
    """Through pin holes (diameter 4.8) between sketch-normal offsets ``z0`` <
    ``z1``, with a 6.2 x 0.8 counterbore at both faces."""
    if not centres:
        return
    s = Sketch(plane_fn())
    part.add_operation(
        Extrusion([Circle(Point(s, x, y), TECHNIC.hole_d / 2.0) for x, y in centres], z1, z0, cut=True)
    )
    if not counterbore:
        return
    d = TECHNIC.counterbore_depth
    for a, b in ((z1 - d, z1), (z0, z0 + d)):
        s = Sketch(plane_fn())
        part.add_operation(
            Extrusion(
                [Circle(Point(s, x, y), TECHNIC.counterbore_d / 2.0) for x, y in centres],
                b,
                a,
                cut=True,
            )
        )


def cut_axle_holes(
    part, plane_fn, centres: Sequence[Point2], z0: float, z1: float, angle: float = 0.0
) -> None:
    """Through cross-shaped axle holes between ``z0`` < ``z1``."""
    if not centres:
        return
    s = Sketch(plane_fn())
    part.add_operation(
        Extrusion([cross_shape(s, c, angle=angle) for c in centres], z1, z0, cut=True)
    )
