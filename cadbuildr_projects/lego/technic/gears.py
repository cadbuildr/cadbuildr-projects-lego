"""Technic gears: module 1 involute spur, bevel, double-bevel, crown and worm
gears, and the large turntable.

All gears are module 1 with 20 degree involute teeth (ISO 53 basic rack,
outline from :func:`cadbuildr.stdlib.power_transmission.gears.spur_gear_part.spur_gear_outline`
with 0.1 module backlash), so two Technic gears mesh at ``(z1 + z2) / 2`` mm.
Frame: gear axis +Z, the gear's mid-plane at z = 0, tooth 0 centred on +X,
cross axle hole at the centre (interface ``axis``, ``TechnicAxleHole``; the
cross arms along X / Y).

Bevel gears are lofts of the involute outline scaled towards the pitch-cone
apex (45 degree pitch cone, so equal bevels mesh at 90 degrees): a straight
conical tooth, the usual approximation of an octoid bevel tooth.
"""

from __future__ import annotations

import math
from typing import ClassVar, Optional

from cadbuildr.foundation import (
    Assembly,
    BoolParameter,
    Circle,
    CompactPolygon,
    Extrusion,
    FloatParameter,
    Loft,
    Part,
    Point,
    Point3D,
    RevoluteJoint,
    Sketch,
    Thread,
    make_anchor,
)
from cadbuildr.foundation.library import Num, OneOf, assembly, part
from cadbuildr.stdlib.power_transmission.gears.spur_gear_part import (
    ADDENDUM,
    DEDENDUM,
    spur_gear_outline,
)

from ._geometry import cut_axle_holes, cut_pin_holes, flat
from .constants import (
    BEVEL_GEAR_PARTS,
    CROWN_GEAR_PARTS,
    DOUBLE_BEVEL_GEAR_PARTS,
    SPUR_GEAR_PARTS,
    TECHNIC,
    TURNTABLE_PART,
    WORM_GEAR_PART,
)
from .interfaces import TechnicAxleHole, TechnicHole

__all__ = [
    "TechnicBevelGear",
    "TechnicCrownGear",
    "TechnicDoubleBevelGear",
    "TechnicSpurGear",
    "TechnicTurntable",
    "TechnicWormGear",
    "technic_gear_outline",
]

M = TECHNIC.module
GEAR_COLOR = "light_bluish_gray"
# Outline resolution: 5 chords per involute flank and 2 per root fillet keep
# the chord error under 0.01 mm at module 1, and serialization fast (the DAG
# lowers every outline vertex to a sketch point).
FLANK_POINTS = 5
FILLET_POINTS = 2


def technic_gear_outline(teeth: int):
    """Closed involute outline (counter-clockwise, tooth 0 on +X) of a module
    1 Technic gear, as (x, y) points."""
    return spur_gear_outline(M, int(teeth), flank_points=FLANK_POINTS, fillet_points=FILLET_POINTS)


class _Gear(Part):
    KIND: ClassVar[str] = "spur"

    def _gear_attrs(self, teeth: int, face_width: float) -> None:
        self.teeth = int(teeth)
        self.module = M
        self.pitch_radius = M * self.teeth / 2.0
        self.outer_radius = self.pitch_radius + ADDENDUM * M
        self.root_radius = self.pitch_radius - DEDENDUM * M
        self.face_width = float(face_width)

    def _axis(self, depth: float) -> None:
        h = depth / 2.0
        cut_axle_holes(self, self.xy, [(0.0, 0.0)], -h, h)
        anchor = self.add_anchor(make_anchor("axis", (0.0, 0.0, 0.0)))
        self.add_interface(TechnicAxleHole(depth=depth), anchor)
        self.add_anchor(make_anchor("top", (0.0, 0.0, h)))
        self.add_anchor(make_anchor("bottom", (0.0, 0.0, -h), z_down=True))

    def _outline(self, scale: float = 1.0, sketch: Optional[Sketch] = None) -> CompactPolygon:
        s = sketch or Sketch(self.xy())
        return CompactPolygon(s, coords=flat(technic_gear_outline(self.teeth), scale))


def _check_teeth(owner: str, teeth, lo: int, hi: int) -> int:
    z = int(teeth)
    if z != teeth or not lo <= z <= hi:
        raise ValueError(f"{owner}: teeth must be an integer {lo}..{hi}, got {teeth!r}")
    return z


@part(
    category="LEGO Technic/Gears",
    name="Technic spur gear",
    standard="Technic system: module 1, 20 deg involute",
    configurations={f"{z}t": dict(teeth=z) for z in (8, 12, 16, 20, 24, 36, 40)},
)
class TechnicSpurGear(_Gear):
    """Module 1 involute spur gear, ``teeth`` 8..60, 3.6 mm face width, cross
    axle hole. Production spur gears: 8t (10928), 16t (94925), 24t (3648),
    40t (3649) (BrickLink); 12 / 20 / 36 teeth exist as double-bevel gears
    (:class:`TechnicDoubleBevelGear`), the spur version is generic.

    Estimated: face width 3.6 mm (half a grid unit). Not modelled: the
    lightening / pin holes of the 24t and 40t gears and the 16t hub.
    """

    def __init__(self, teeth: Num(min=8, max=60, step=1, integer=True, unit=None) = 24,
                 color: str = GEAR_COLOR):
        super().__init__()
        z = _check_teeth("TechnicSpurGear", teeth, 8, 60)
        self._gear_attrs(z, TECHNIC.thin_thickness)
        self.part_number = SPUR_GEAR_PARTS.get(z)
        h = self.face_width / 2.0
        self.add_operation(Extrusion(self._outline(), h, -h))
        self._axis(self.face_width)
        self.paint(color)


@part(
    category="LEGO Technic/Gears",
    name="Technic bevel gear",
    standard="Technic system: module 1, 45 deg pitch cone",
    configurations={"12t": dict(teeth=12), "20t": dict(teeth=20)},
)
class TechnicBevelGear(_Gear):
    """Single bevel gear, module 1, 45 deg pitch cone: teeth taper from the
    back face (z = -h, full size) towards the apex on +Z. Two equal bevel
    gears mesh at 90 deg. Part numbers 6589 (12t), 32198 (20t), BrickLink.

    Estimated: face width 3.6 mm.
    """

    def __init__(self, teeth: OneOf[[12, 20]] = 12, color: str = "tan"):
        super().__init__()
        z = _check_teeth("TechnicBevelGear", teeth, 12, 20)
        if z not in BEVEL_GEAR_PARTS:
            raise ValueError(f"TechnicBevelGear: teeth must be 12 or 20, got {teeth!r}")
        self._gear_attrs(z, TECHNIC.thin_thickness)
        self.part_number = BEVEL_GEAR_PARTS[z]
        h = self.face_width / 2.0
        k = (self.pitch_radius - self.face_width) / self.pitch_radius
        s0 = Sketch(self.xy().get_parallel_plane(-h))
        s1 = Sketch(self.xy().get_parallel_plane(h))
        self.add_operation(Loft([self._outline(1.0, s0), self._outline(k, s1)], ruled=True))
        self._axis(self.face_width)
        self.cone_apex = (0.0, 0.0, -h + self.pitch_radius)
        self.paint(color)


@part(
    category="LEGO Technic/Gears",
    name="Technic double-bevel gear",
    standard="Technic system: module 1, 45 deg double cone",
    configurations={f"{z}t": dict(teeth=z) for z in (12, 20, 28, 36)},
)
class TechnicDoubleBevelGear(_Gear):
    """Double-bevel gear: full-size teeth at the mid-plane tapering at 45 deg
    to both faces, so it meshes as a spur gear (parallel axes) and as a bevel
    gear (90 deg). Part numbers 32270 (12t), 32269 (20t), 46372 (28t), 32498
    (36t), BrickLink.

    Estimated: face width 3.6 mm (1.8 mm per cone).
    """

    def __init__(self, teeth: OneOf[[12, 20, 28, 36]] = 20, color: str = "black"):
        super().__init__()
        z = _check_teeth("TechnicDoubleBevelGear", teeth, 12, 36)
        if z not in DOUBLE_BEVEL_GEAR_PARTS:
            raise ValueError(f"TechnicDoubleBevelGear: teeth must be 12, 20, 28 or 36, got {teeth!r}")
        self._gear_attrs(z, TECHNIC.thin_thickness)
        self.part_number = DOUBLE_BEVEL_GEAR_PARTS[z]
        h = self.face_width / 2.0
        k = (self.pitch_radius - h) / self.pitch_radius
        sections = [
            self._outline(k, Sketch(self.xy().get_parallel_plane(-h))),
            self._outline(1.0, Sketch(self.xy())),
            self._outline(k, Sketch(self.xy().get_parallel_plane(h))),
        ]
        self.add_operation(Loft(sections, ruled=True))
        self._axis(self.face_width)
        self.paint(color)


@part(
    category="LEGO Technic/Gears",
    name="Technic crown gear",
    standard="Technic system: module 1, spur + crown teeth",
    configurations={"24t": dict(teeth=24)},
)
class TechnicCrownGear(_Gear):
    """24-tooth crown gear: a 3.6 mm involute spur gear whose teeth carry on
    2.0 mm beyond its +Z face as crown teeth (the rim only, inside the root
    circle the face stays flat), so it meshes with a spur gear at 90 deg as
    well as in parallel. Part number 3650 (BrickLink).

    Estimated: crown tooth height 2.0 mm.
    """

    CROWN: ClassVar[float] = 2.0

    def __init__(self, teeth: OneOf[[24]] = 24, color: str = GEAR_COLOR):
        super().__init__()
        if teeth not in CROWN_GEAR_PARTS:
            raise ValueError(f"TechnicCrownGear: only 24 teeth, got {teeth!r}")
        self._gear_attrs(int(teeth), TECHNIC.thin_thickness)
        self.part_number = CROWN_GEAR_PARTS[self.teeth]
        h = self.face_width / 2.0
        self.add_operation(Extrusion(self._outline(), h + self.CROWN, -h))
        inner = Circle(Point(Sketch(self.xy()), 0.0, 0.0), self.root_radius - 0.25)
        self.add_operation(Extrusion(inner, h + self.CROWN, h, cut=True))
        self._axis(self.face_width)
        self.paint(color)


@part(
    category="LEGO Technic/Gears",
    name="Technic worm gear",
    standard="Technic system: module 1 single-start worm",
)
class TechnicWormGear(_Gear):
    """Single-start worm, module 1 (axial pitch pi mm, lead pi mm, right
    hand), two grid units long (z = -7.8 .. 7.8), cross axle hole;
    interfaces ``u0`` (z = -4) and ``u1`` (+4). One turn advances a meshing
    gear by one tooth. Pitch radius 4 mm, so the worm meshes a 24t gear at 16
    mm (2 studs), an 8t at 8 mm and a 40t at 24 mm. Thread: 20 deg flanks,
    addendum 1 m, dedendum 1.25 m (ISO 53 rack in the axial section). Part
    number 4716 (BrickLink).

    Estimated: pitch diameter 8 mm (outer 10 mm), length 15.6 mm.
    """

    KIND: ClassVar[str] = "worm"
    PITCH_R: ClassVar[float] = 4.0

    def __init__(self, color: str = GEAR_COLOR):
        super().__init__()
        self.teeth = 1  # starts
        self.module = M
        self.pitch_radius = self.PITCH_R
        self.outer_radius = self.PITCH_R + ADDENDUM * M
        self.root_radius = self.PITCH_R - DEDENDUM * M
        self.lead = math.pi * M
        h = TECHNIC.pin_half
        self.face_width = 2 * h
        self.part_number = WORM_GEAR_PART
        core = Circle(Point(Sketch(self.xy()), 0.0, 0.0), self.root_radius)
        self.add_operation(Extrusion(core, h, -h))
        t20 = math.tan(math.radians(20.0))
        p = self.lead
        hb = p / 4 + DEDENDUM * M * t20  # half tooth width at the root
        ht = p / 4 - ADDENDUM * M * t20  # at the tip
        depth = (ADDENDUM + DEDENDUM) * M
        sk = Sketch(self.xz())
        sk.pencil.move_to(-0.05, -hb)
        sk.pencil.line_to(depth, -ht)
        sk.pencil.line_to(depth, ht)
        sk.pencil.line_to(-0.05, hb)
        profile = sk.pencil.close()
        self.thread_start = -h + p / 2
        self.add_operation(Thread(
            profile=profile, pitch=p, height=2 * h - p, radius=self.root_radius,
            center=Point3D(0.0, 0.0, self.thread_start), dir=Point3D(0.0, 0.0, 1.0),
        ))
        cut_axle_holes(self, self.xy, [(0.0, 0.0)], -h, h)
        for name, z in (("u0", -TECHNIC.pitch / 2), ("u1", TECHNIC.pitch / 2)):
            anchor = self.add_anchor(make_anchor(name, (0.0, 0.0, z)))
            self.add_interface(TechnicAxleHole(depth=TECHNIC.pitch), anchor)
        self.add_anchor(make_anchor("axis", (0.0, 0.0, 0.0)))
        self.paint(color)

    def thread_axial_position(self, angle: float) -> float:
        """Axial z (mod lead) of the thread centre in the worm's own
        direction ``angle`` (rad about +Z, from +X)."""
        return self.thread_start + (angle / (2 * math.pi)) * self.lead


class _TurntableBase(Part):
    def __init__(self, color: str):
        super().__init__()
        r, t = TECHNIC.pitch * 3.0 - 0.1, 4.0
        self.add_operation(Extrusion(Circle(Point(Sketch(self.xy()), 0, 0), r), 0.0, -t))
        holes = [(x * TECHNIC.pitch, y * TECHNIC.pitch) for x, y in ((-2, -2), (2, -2), (2, 2), (-2, 2))]
        cut_pin_holes(self, self.xy, holes, -t, 0.0, counterbore=False)
        for i, (x, y) in enumerate(holes):
            anchor = self.add_anchor(make_anchor(f"h{i}", (x, y, -t / 2)))
            self.add_interface(TechnicHole(depth=t), anchor, group="holes")
        self.add_anchor(make_anchor("bearing", (0.0, 0.0, 0.0)))
        self.paint(color)


class _TurntableTop(_Gear):
    def __init__(self, teeth: int, color: str):
        super().__init__()
        self._gear_attrs(teeth, 4.0)
        self.add_operation(Extrusion(self._outline(), 4.0, 0.0))
        inner = Circle(Point(Sketch(self.xy()), 0.0, 0.0), 8.0)
        self.add_operation(Extrusion(inner, 4.0, 0.0, cut=True))
        self.add_anchor(make_anchor("bearing", (0.0, 0.0, 0.0)))
        self.add_anchor(make_anchor("axis", (0.0, 0.0, 2.0)))
        self.paint(color)


@assembly(category="LEGO Technic/Gears", name="Technic turntable (large)",
      standard="Technic system: module 1, 56 teeth")
class TechnicTurntable(Assembly):
    """Large turntable: a 47.8 mm base disc with four pin holes on a 4 x 4
    stud square, and a 56-tooth module 1 ring gear on top that turns on it
    (``RevoluteJoint`` ``turn``, set ``angle`` in rad). ``top`` exposes the
    ring gear (``teeth``, ``pitch_radius``) for meshing; a 24t driving it gives
    56 : 24. Part number 48452 (BrickLink).

    Estimated: base 4.0 mm, ring gear 4.0 mm thick, ring bore 16 mm.
    """

    def __init__(self, angle: Num(min=-6.3, max=6.3, step=0.1, unit="rad") = 0.0,
                 color: str = "dark_bluish_gray"):
        super().__init__()
        self.part_number = TURNTABLE_PART
        base, top = _TurntableBase(color), _TurntableTop(56, "light_bluish_gray")
        self.ground(base.anchor("bearing"))
        turn = RevoluteJoint(
            parent_anchor=base.anchor("bearing"),
            child_anchor=top.anchor("bearing"),
            angle=FloatParameter(value=float(angle)),
            flip=BoolParameter(value=False),
        )
        self.add_joint(turn)
        for name, value in (("base", base), ("top", top), ("turn", turn)):
            object.__setattr__(self, name, value)

