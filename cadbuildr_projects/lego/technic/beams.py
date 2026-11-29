"""Technic beams (liftarms), thin beams, bent beams and studded Technic bricks.

Frame convention for beams: hole ``h0`` at the origin, the beam along +X,
hole axes along +Z, the beam mid-plane at z = 0. Every hole carries an
anchor ``h<i>`` with a ``TechnicHole`` (or ``TechnicAxleHole``) interface,
so beams join with ``assembly.connect(beam.interface("h0"), pin.interface("a"))``.
"""

from __future__ import annotations

import math
from typing import List, Optional, Sequence, Tuple

from cadbuildr.foundation import Circle, Extrusion, Part, Point, Sketch, make_anchor
from cadbuildr.foundation.checks import issue
from cadbuildr.foundation.library import Num, part

from ..brick import LegoBrick
from ._geometry import cut_axle_holes, cut_pin_holes, stadium
from .constants import (
    BEAM_PARTS,
    BENT_BEAM_PARTS,
    BRICK_PARTS,
    TECHNIC,
    THIN_BEAM_PARTS,
    bricklink_url,
)
from .interfaces import TechnicAxleHole, TechnicHole

__all__ = ["TechnicBeam", "TechnicBentBeam", "TechnicBrick", "TechnicThinBeam"]

BEAM_COLOR = "light_bluish_gray"
P = TECHNIC.pitch


class _HoledBeam(Part):
    """Shared body: a chain of stadium segments through the hole centres."""

    def _build_beam(
        self,
        centres: Sequence[Tuple[float, float]],
        thickness: float,
        axle_holes: Sequence[int] = (),
        segments: Optional[Sequence[Tuple[int, int]]] = None,
    ) -> None:
        r = TECHNIC.beam_width / 2.0
        t = thickness / 2.0
        if segments is None:
            segments = [(0, len(centres) - 1)]
        for a, b in segments:
            shape = stadium(Sketch(self.xy()), centres[a], centres[b], r)
            self.add_operation(Extrusion(shape, t, -t))
        axle = set(axle_holes)
        pins = [c for i, c in enumerate(centres) if i not in axle]
        crosses = [c for i, c in enumerate(centres) if i in axle]
        # Thin beams have no counterbore: it would take 1.6 of their 3.6 mm.
        cut_pin_holes(self, self.xy, pins, -t, t, counterbore=thickness > 4.0)
        cut_axle_holes(self, self.xy, crosses, -t, t)
        self.hole_centres = [tuple(c) for c in centres]
        self.axle_hole_indices = sorted(axle)
        for i, (x, y) in enumerate(centres):
            anchor = self.add_anchor(make_anchor(f"h{i}", (x, y, 0.0)))
            spec = TechnicAxleHole(depth=thickness) if i in axle else TechnicHole(depth=thickness)
            self.add_interface(spec, anchor, group="holes")
        self.thickness = thickness

    def hole(self, i: int):
        """Interface of hole ``i`` (negative counts from the far end)."""
        n = len(self.hole_centres)
        if not -n <= i < n:
            raise IndexError(f"{type(self).__name__} has holes 0..{n - 1}, got {i}")
        return self.interface(f"h{i % n}")


@part(
    category="LEGO Technic/Beams",
    name="Technic beam (thick liftarm)",
    standard="Technic system: 8 mm pitch, 7.2 mm beam, 4.8 mm pin holes",
    configurations={f"1 x {n}": dict(length=n) for n in (2, 3, 5, 7, 9, 11, 13, 15)},
)
class TechnicBeam(_HoledBeam):
    """Studless thick beam (liftarm) with ``length`` round pin holes.

    Body: a 7.2 mm wide, 7.2 mm thick slot of length ``(length - 1) * 8 +
    7.2`` with semicircular ends; through holes 4.8 mm with a 6.2 x 0.8 mm
    counterbore on both faces (constants module sources). Production lengths
    are the odd counts 3-15 and 2 (BrickArchitect beam category,
    https://brickarchitect.com/parts/category-157); other counts build and
    ``__checks__`` reports them as non-production.
    """

    def __init__(self, length: Num(min=2, max=15, step=1, integer=True, unit=None) = 5,
                 color: str = BEAM_COLOR):
        super().__init__()
        n = int(length)
        if n != length or not 2 <= n <= 15:
            raise ValueError(f"TechnicBeam: length must be an integer 2..15 holes, got {length!r}")
        self.length = n
        self.part_number = BEAM_PARTS.get(n)
        self._build_beam([(i * P, 0.0) for i in range(n)], TECHNIC.beam_width)
        self.paint(color)

    @property
    def size(self) -> Tuple[float, float, float]:
        """Overall (x, y, z) size in mm."""
        w = TECHNIC.beam_width
        return ((self.length - 1) * P + w, w, w)

    @property
    def volume(self) -> float:
        """Material volume (mm^3): slot body less the counterbored holes."""
        w, t = TECHNIC.beam_width, TECHNIC.beam_width
        r, d = w / 2.0, TECHNIC.counterbore_depth
        body = ((self.length - 1) * P * w + math.pi * r * r) * t
        hole = math.pi * ((TECHNIC.hole_d / 2) ** 2 * (t - 2 * d) + (TECHNIC.counterbore_d / 2) ** 2 * 2 * d)
        return body - self.length * hole

    def __checks__(self):
        if self.part_number is None:
            return [issue(
                "info", "technic.non_production_length",
                f"no production thick beam has {self.length} holes (production: "
                f"{sorted(BEAM_PARTS)}).",
            )]
        return []


@part(
    category="LEGO Technic/Beams",
    name="Technic thin beam (half-width liftarm)",
    standard="Technic system: 8 mm pitch, 3.6 mm thin beam",
    configurations={f"thin 1 x {n}": dict(length=n) for n in sorted(THIN_BEAM_PARTS)},
)
class TechnicThinBeam(_HoledBeam):
    """Thin liftarm: half the thickness of a beam (3.6 mm), 7.2 mm wide.

    ``end_holes``: ``"axle"`` (cross holes at both ends, as most thin
    liftarms) or ``"pin"``; ``"auto"`` follows the production part (thin 1 x 6
    has round holes only). Part numbers: BrickLink (constants module).

    Estimated: thickness 3.6 mm (half of 7.2); no counterbores.
    """

    def __init__(self, length: Num(min=2, max=15, step=1, integer=True, unit=None) = 3,
                 end_holes: str = "auto", color: str = BEAM_COLOR):
        super().__init__()
        n = int(length)
        if n != length or not 2 <= n <= 15:
            raise ValueError(f"TechnicThinBeam: length must be an integer 2..15, got {length!r}")
        if end_holes not in ("auto", "axle", "pin"):
            raise ValueError(f"TechnicThinBeam: end_holes must be 'auto', 'axle' or 'pin', got {end_holes!r}")
        if end_holes == "auto":
            end_holes = "pin" if n == 6 or n > 7 else "axle"
        self.length, self.end_holes = n, end_holes
        self.part_number = THIN_BEAM_PARTS.get(n) if (end_holes == "pin") == (n == 6) else None
        axle = (0, n - 1) if end_holes == "axle" else ()
        self._build_beam([(i * P, 0.0) for i in range(n)], TECHNIC.thin_thickness, axle_holes=axle)
        self.paint(color)


@part(
    category="LEGO Technic/Beams",
    name="Technic bent beam",
    standard="Technic system: 8 mm pitch; 53.13 deg bend (3-4-5 triangle)",
    configurations={
        "3 x 5 L-shape": dict(arm_a=3, arm_b=5, angle=90.0),
        "1 x 7 bent (4-4)": dict(arm_a=4, arm_b=4, angle=53.13),
        "1 x 9 bent (6-4)": dict(arm_a=6, arm_b=4, angle=53.13),
        "1 x 9 bent (7-3)": dict(arm_a=7, arm_b=3, angle=53.13),
    },
)
class TechnicBentBeam(_HoledBeam):
    """Bent thick liftarm: arm A of ``arm_a`` holes along +X ending at the
    bend hole, then arm B of ``arm_b`` holes (sharing the bend hole) turned by
    ``angle`` degrees towards +Y.

    53.13 deg = atan(4/3): the bend of the production bent liftarms, which puts
    holes on the 3-4-5 Pythagorean grid; 90 deg gives the L-shapes. The
    53.13 deg parts have axle holes at both ends (``axle_ends="auto"``).
    Part numbers: BrickLink (constants module).

    Estimated: end-hole types of the bent parts from catalogue photos.
    """

    def __init__(self, arm_a: Num(min=2, max=9, step=1, integer=True, unit=None) = 4,
                 arm_b: Num(min=2, max=9, step=1, integer=True, unit=None) = 4,
                 angle: Num(min=10, max=135, step=0.01, unit="deg") = 53.13,
                 axle_ends: str = "auto", color: str = BEAM_COLOR):
        super().__init__()
        a, b = int(arm_a), int(arm_b)
        if a != arm_a or b != arm_b or a < 2 or b < 2:
            raise ValueError(f"TechnicBentBeam: arms need at least 2 holes, got {arm_a!r}, {arm_b!r}")
        if not 10.0 <= float(angle) <= 135.0:
            raise ValueError(f"TechnicBentBeam: angle must be 10..135 deg, got {angle!r}")
        if axle_ends not in ("auto", "yes", "no"):
            raise ValueError(f"TechnicBentBeam: axle_ends must be 'auto', 'yes' or 'no', got {axle_ends!r}")
        self.arm_a, self.arm_b, self.angle = a, b, float(angle)
        key = next((k for k in BENT_BEAM_PARTS if k[:2] == (a, b) and abs(k[2] - self.angle) < 0.05), None)
        self.part_number = BENT_BEAM_PARTS[key] if key else None
        if axle_ends == "auto":
            axle_ends = "yes" if key is not None and key[2] < 89.0 else "no"
        bend = ((a - 1) * P, 0.0)
        th = math.radians(self.angle)
        centres: List[Tuple[float, float]] = [(i * P, 0.0) for i in range(a)]
        centres += [(bend[0] + j * P * math.cos(th), j * P * math.sin(th)) for j in range(1, b)]
        n = len(centres)
        axle = (0, n - 1) if axle_ends == "yes" else ()
        self._build_beam(centres, TECHNIC.beam_width, axle_holes=axle,
                         segments=[(0, a - 1), (a - 1, n - 1)])
        self.paint(color)


@part(
    category="LEGO Technic/Bricks",
    name="Technic brick 1 x N with holes",
    standard="LEGO system brick 9.6 mm + Technic holes",
    configurations={f"1 x {n}": dict(length=n) for n in sorted(BRICK_PARTS)},
)
class TechnicBrick(LegoBrick):
    """Studded Technic brick, 1 x ``length`` studs (even, 2-16), ``length - 1`` pin holes
    across its width (along Y) between the studs.

    The LEGO brick body (9.6 mm high, 7.8 mm wide, 1.2 mm walls, studs) comes
    from :class:`LegoBrick`; the holes are 4.8 mm with 6.2 x 0.8 mm
    counterbores, each in a 7.0 mm boss that bridges the inner cavity (no
    anti-stud tubes: the bosses between the studs hold the studs below).
    Anchors ``h<i>`` (TechnicHole, +Z along -Y) keep the brick's own
    ``top`` / ``bottom`` / ``seat`` stud anchors. Part numbers: BrickLink
    (constants module).

    Estimated: hole axis 5.8 mm above the base, boss diameter 7.0 mm.
    """

    def __init__(self, length: Num(min=2, max=16, step=2, integer=True, unit=None) = 4,
                 color: str = "light_bluish_gray"):
        n = int(length)
        if n != length or not 2 <= n <= 16 or n % 2:
            raise ValueError(f"TechnicBrick: length must be an even integer 2..16 studs (the production sizes), got {length!r}")
        super().__init__(n_length=n, n_width=1, color=color)
        self.length = n
        self.part_number = BRICK_PARTS.get(n)
        x0 = -n * P / 2.0  # stud grid edge (the body is 0.1 mm inside it)
        centres = [(x0 + (i + 1) * P, TECHNIC.brick_hole_z) for i in range(n - 1)]
        half_w = self.brick_width_mm / 2.0
        boss = Sketch(self.xz())
        self.add_operation(
            Extrusion([Circle(Point(boss, x, z), 3.5) for x, z in centres], half_w, -half_w)
        )
        cut_pin_holes(self, self.xz, centres, -half_w, half_w)
        self.hole_centres = centres
        for i, (x, z) in enumerate(centres):
            anchor = self.add_anchor(make_anchor(f"h{i}", (x, 0.0, z), z_axis=(0.0, -1.0, 0.0)))
            self.add_interface(TechnicHole(depth=self.brick_width_mm), anchor, group="holes")

    def _build_inner_tubes(self) -> None:
        """No tubes: in a 1 x N Technic brick the hole bosses take their place
        (they bridge the cavity between the studs)."""

    def hole(self, i: int):
        return self.interface(f"h{i % len(self.hole_centres)}")

