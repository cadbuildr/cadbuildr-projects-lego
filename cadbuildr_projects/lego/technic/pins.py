"""Technic pins, axles, bushes and axle / pin connectors.

Frames: every round part is built along +Z. Pins are centred on their collar
(the collar at z = 0); ``TechnicPin`` interfaces sit at the centre of each
grid unit of the pin (``a`` at z = +4, ``b`` at z = -4, ``c`` at z = +12 on a
3L pin), so a pin joins beams whose mid-planes are 8 mm apart. Axles start at
z = 0 and carry a ``TechnicAxle`` interface ``u<i>`` at the centre of each
8 mm unit (z = 4 + 8 i).
"""

from __future__ import annotations

import math
from typing import ClassVar, List, Sequence, Tuple

from cadbuildr.foundation import (
    Axis,
    Circle,
    Extrusion,
    Lathe,
    Line,
    Part,
    Point,
    Rectangle,
    Sketch,
    make_anchor,
    plane_from_normal,
)
from cadbuildr.foundation.checks import issue
from cadbuildr.foundation.library import Num, part

from ._geometry import cross_shape, cut_axle_holes, cut_pin_holes
from .constants import (
    ANGLE_CONNECTORS,
    AXLE_CONNECTOR_PARTS,
    AXLE_PARTS,
    AXLE_STOP_PARTS,
    BUSH_PARTS,
    PIN_PARTS,
    TECHNIC,
)
from .interfaces import TechnicAxle as AxleIface, TechnicAxleHole, TechnicHole, TechnicPin as PinIface

__all__ = [
    "TechnicAngleConnector",
    "TechnicAxle",
    "TechnicAxleConnector",
    "TechnicBush",
    "TechnicHalfBush",
    "TechnicHalfPin",
    "TechnicPin",
    "TechnicPinWithAxle",
    "TechnicTowballPin",
]

P = TECHNIC.pitch
R_PIN = TECHNIC.hole_d / 2.0
R_COLLAR = TECHNIC.pin_collar_d / 2.0
W_COLLAR = TECHNIC.pin_collar_w / 2.0
R_BORE = 1.5  # Estimated: pins are hollow, bore 3.0 mm
CHAMFER = 0.3  # Estimated: lead-in chamfer at pin tips


def _revolve(part: Part, rz: Sequence[Tuple[float, float]]) -> None:
    """Revolve a closed (r, z) outline (r >= 0) about the part Z axis."""
    s = Sketch(part.xz())
    s.pencil.move_to(*rz[0])
    for p in rz[1:]:
        s.pencil.line_to(*p)
    shape = s.pencil.close()
    part.add_operation(Lathe(shape, Axis(Line(s.origin, Point(s, 0.0, 1.0)))))


def _shaft_outline(z_lo: float, z_hi: float, bore: bool, chamfer_lo=True, chamfer_hi=True,
                   collar: bool = True) -> List[Tuple[float, float]]:
    """(r, z) outline of a pin shaft from z_lo to z_hi with the collar at 0."""
    r_in = R_BORE if bore else 0.0
    c_lo = CHAMFER if chamfer_lo else 0.0
    c_hi = CHAMFER if chamfer_hi else 0.0
    out = [(r_in, z_lo), (R_PIN - c_lo, z_lo), (R_PIN, z_lo + c_lo)]
    if collar and abs(z_hi - W_COLLAR) < 1e-9:  # the shaft ends at the collar top
        return out + [(R_PIN, -W_COLLAR), (R_COLLAR, -W_COLLAR + 0.2), (R_COLLAR, W_COLLAR), (r_in, W_COLLAR)]
    if collar and z_lo < -W_COLLAR and z_hi > W_COLLAR:
        out += [(R_PIN, -W_COLLAR), (R_COLLAR, -W_COLLAR + 0.2), (R_COLLAR, W_COLLAR - 0.2), (R_PIN, W_COLLAR)]
    out += [(R_PIN, z_hi - c_hi), (R_PIN - c_hi, z_hi), (r_in, z_hi)]
    return [p for i, p in enumerate(out) if i == 0 or p != out[i - 1]]


def _end_slot(part: Part, z_end: float, inward: float) -> None:
    """Slit across the pin end at ``z_end`` (``inward`` = -1 at the top end)."""
    s = Sketch(part.xz())
    w, d = TECHNIC.pin_slot_w, TECHNIC.pin_slot_depth
    z0, z1 = sorted((z_end, z_end + inward * d))
    rect = Rectangle.from_center_and_sides(Point(s, 0.0, (z0 + z1) / 2.0), w, z1 - z0)
    part.add_operation(Extrusion(rect, R_COLLAR + 0.5, -(R_COLLAR + 0.5), cut=True))


def _friction_ridges(part: Part, z0: float, z1: float) -> None:
    """Two short ridges (0.1 mm proud) on +/-X between z0 and z1."""
    s = Sketch(part.xz())
    shapes = [
        Rectangle.from_center_and_sides(Point(s, sx * (R_PIN - 0.05), (z0 + z1) / 2.0), 0.3, z1 - z0)
        for sx in (-1.0, 1.0)
    ]
    part.add_operation(Extrusion(shapes, 0.35, -0.35))


def _pin_anchor(part: Part, name: str, z: float, friction: bool) -> None:
    anchor = part.add_anchor(make_anchor(name, (0.0, 0.0, z)))
    part.add_interface(PinIface(friction=bool(friction)), anchor, group="pin")


def _axle_anchor(part: Part, name: str, z: float) -> None:
    anchor = part.add_anchor(make_anchor(name, (0.0, 0.0, z)))
    part.add_interface(AxleIface(), anchor, group="axle")


@part(
    category="LEGO Technic/Pins",
    name="Technic pin",
    standard="Technic system: 4.8 mm pin, 6.2 mm collar",
    configurations={
        "2L friction": dict(length=2, friction=True),
        "2L frictionless": dict(length=2, friction=False),
        "3L friction": dict(length=3, friction=True),
        "3L frictionless": dict(length=3, friction=False),
    },
)
class TechnicPin(Part):
    """Technic connector pin, ``length`` 2 or 3 grid units, with or without
    friction ridges.

    Hollow 4.8 mm shaft with slit ends, a collar at z = 0 that sits in the
    beam counterbores; a 3L pin has its long side on +Z. Interfaces ``a``
    (+4), ``b`` (-4) and on 3L ``c`` (+12): ``TechnicPin(friction)`` - a
    frictionless pin turns in its holes (revolute), a friction pin holds
    (rigid). Part numbers 2780 / 3673 / 6558 / 32556 (BrickLink).

    Estimated: each unit 7.8 mm (8 mm less 0.2 mm), collar 6.0 x 1.6 mm,
    bore 3.0 mm, slits 0.8 x 3.4 mm, ridges 0.1 mm proud.
    """

    def __init__(self, length: Num(min=2, max=3, step=1, integer=True, unit=None) = 2,
                 friction: bool = True, color: str | None = None):
        super().__init__()
        if length not in (2, 3):
            raise ValueError(f"TechnicPin: length must be 2 or 3, got {length!r}")
        self.length, self.friction = int(length), bool(friction)
        self.part_number = PIN_PARTS[("pin" if length == 2 else "pin3", self.friction)]
        z_hi = TECHNIC.pin_half + (P if length == 3 else 0.0)
        z_lo = -TECHNIC.pin_half
        _revolve(self, _shaft_outline(z_lo, z_hi, bore=True))
        _end_slot(self, z_hi, -1.0)
        _end_slot(self, z_lo, 1.0)
        if self.friction:
            for a, b in ((1.4, 4.2), (-4.2, -1.4)):
                _friction_ridges(self, a, b)
        _pin_anchor(self, "a", P / 2.0, self.friction)
        _pin_anchor(self, "b", -P / 2.0, self.friction)
        if length == 3:
            _pin_anchor(self, "c", 1.5 * P, self.friction)
        if color is None:
            color = ("blue" if length == 3 else "black") if self.friction else "light_bluish_gray"
        self.paint(color)


@part(
    category="LEGO Technic/Pins",
    name="Technic pin with axle",
    standard="Technic system: pin half + axle half",
    configurations={"friction": dict(friction=True), "frictionless": dict(friction=False)},
)
class TechnicPinWithAxle(Part):
    """Pin half (``b``, -Z) with collar and an axle half (``a``, +Z).

    ``b``: ``TechnicPin(friction)``; ``a``: ``TechnicAxle``. Part numbers 43093
    (friction) / 3749 (frictionless), BrickLink.

    Estimated: as :class:`TechnicPin`; axle half 0.8..7.8 mm.
    """

    def __init__(self, friction: bool = True, color: str | None = None):
        super().__init__()
        self.friction = bool(friction)
        self.part_number = PIN_PARTS[("pin_axle", self.friction)]
        _revolve(self, _shaft_outline(-TECHNIC.pin_half, W_COLLAR, bore=True, chamfer_hi=False))
        _end_slot(self, -TECHNIC.pin_half, 1.0)
        if self.friction:
            _friction_ridges(self, -4.2, -1.4)
        s = Sketch(self.xy())
        self.add_operation(Extrusion(cross_shape(s, tip_d=TECHNIC.axle_d), TECHNIC.pin_half, W_COLLAR - 0.1))
        _pin_anchor(self, "b", -P / 2.0, self.friction)
        _axle_anchor(self, "a", P / 2.0)
        self.paint(color or ("blue" if self.friction else "tan"))


@part(category="LEGO Technic/Pins", name="Technic half pin", standard="Technic system: 4.8 mm pin")
class TechnicHalfPin(Part):
    """Half pin: one pin half (``b``, -Z) under the collar and a stud-sized
    head (4.8 x 1.7 mm) above it that clips into a brick underside.

    Part number 4274 (BrickLink). Estimated: head height 1.7 mm (LEGO stud
    height, :mod:`..constants`), collar and shaft as :class:`TechnicPin`.
    """

    def __init__(self, color: str = "light_bluish_gray"):
        super().__init__()
        self.part_number = PIN_PARTS[("half_pin", False)]
        _revolve(self, _shaft_outline(-TECHNIC.pin_half, W_COLLAR + 1.7, bore=True, chamfer_hi=False))
        _end_slot(self, -TECHNIC.pin_half, 1.0)
        _pin_anchor(self, "b", -P / 2.0, False)
        self.add_anchor(make_anchor("head", (0.0, 0.0, W_COLLAR + 1.7)))
        self.paint(color)


@part(category="LEGO Technic/Pins", name="Technic towball pin", standard="Technic system: 4.8 mm pin")
class TechnicTowballPin(Part):
    """Friction pin half (``b``, -Z) with a towball on a neck above the collar.

    Part number 6628 (BrickLink). Anchor ``ball`` at the ball centre.

    Estimated: ball 5.9 mm centred 4.4 mm above the collar centre, neck 3.0 mm.
    """

    BALL_D: ClassVar[float] = 5.9

    def __init__(self, color: str = "black"):
        super().__init__()
        self.part_number = PIN_PARTS[("towball", True)]
        rb, zb = self.BALL_D / 2.0, 4.4
        _revolve(self, _shaft_outline(-TECHNIC.pin_half, W_COLLAR, bore=False, chamfer_hi=False))
        _end_slot(self, -TECHNIC.pin_half, 1.0)
        _friction_ridges(self, -4.2, -1.4)
        # Neck and ball as one revolved outline (ball as a polyline arc).
        z_neck = zb - math.sqrt(rb * rb - 1.5 * 1.5)
        rz = [(0.0, W_COLLAR - 0.1), (1.5, W_COLLAR - 0.1), (1.5, z_neck)]
        a0 = math.asin((z_neck - zb) / rb)
        for k in range(1, 17):
            a = a0 + (math.pi / 2 - a0) * k / 16
            rz.append((rb * math.cos(a), zb + rb * math.sin(a)))
        rz[-1] = (0.0, zb + rb)
        _revolve(self, rz)
        _pin_anchor(self, "b", -P / 2.0, True)
        self.add_anchor(make_anchor("ball", (0.0, 0.0, zb)))
        self.paint(color)


@part(
    category="LEGO Technic/Axles",
    name="Technic axle",
    standard="Technic system: 4.8 mm cross axle, 8 mm units",
    configurations={**{f"axle {n}": dict(length=n) for n in range(2, 13)},
                    **{f"axle {n} with stop": dict(length=n, stop=True) for n in sorted(AXLE_STOP_PARTS)}},
)
class TechnicAxle(Part):
    """Cross axle of ``length`` grid units (``length * 8`` mm, LDraw n x 20
    LDU), optionally with an end stop at z = 0.

    Cross 4.75 mm tip to tip, arms 1.8 mm, round arm tips. Interfaces
    ``u0 .. u<length-1>`` (``TechnicAxle``) at the unit centres. The stop is
    a 6.0 x 0.8 mm disc that seats in a counterbore. Part numbers: BrickLink
    (constants module); length 2 is the notched axle 32062 (notches not
    modelled).

    Estimated: stop disc 6.0 x 0.8 mm.
    """

    def __init__(self, length: Num(min=2, max=16, step=1, integer=True, unit=None) = 4,
                 stop: bool = False, color: str | None = None):
        super().__init__()
        n = int(length)
        if n != length or not 2 <= n <= 16:
            raise ValueError(f"TechnicAxle: length must be an integer 2..16 units, got {length!r}")
        self.length, self.stop = n, bool(stop)
        self.part_number = (AXLE_STOP_PARTS if stop else AXLE_PARTS).get(n)
        L = n * P
        self.add_operation(Extrusion(cross_shape(Sketch(self.xy()), tip_d=TECHNIC.axle_d), L, 0.0))
        if stop:
            disc = Circle(Point(Sketch(self.xy()), 0.0, 0.0), R_COLLAR)
            self.add_operation(Extrusion(disc, TECHNIC.counterbore_depth, 0.0))
        for i in range(n):
            _axle_anchor(self, f"u{i}", P / 2.0 + i * P)
        self.add_anchor(make_anchor("end_a", (0.0, 0.0, 0.0), z_down=True))
        self.add_anchor(make_anchor("end_b", (0.0, 0.0, L)))
        self.paint(color or ("light_bluish_gray" if n % 2 else "black"))

    def unit(self, i: int):
        """Interface of unit ``i`` (negative counts from the far end)."""
        return self.interface(f"u{i % self.length}")

    def __checks__(self):
        if self.part_number is None:
            return [issue("info", "technic.non_production_length",
                          f"no production axle of length {self.length}{' with stop' if self.stop else ''}.")]
        return []


def _axle_hole_part(part: Part, z0: float, z1: float, names: Sequence[Tuple[str, float]]) -> None:
    cut_axle_holes(part, part.xy, [(0.0, 0.0)], z0, z1)
    for name, z in names:
        anchor = part.add_anchor(make_anchor(name, (0.0, 0.0, z)))
        part.add_interface(TechnicAxleHole(depth=z1 - z0), anchor)


@part(category="LEGO Technic/Axles", name="Technic bush", standard="Technic system: axle bush")
class TechnicBush(Part):
    """Full bush: 6.0 mm barrel with a 7.2 mm flange on +Z, one grid unit
    long (7.8 mm, centred), cross hole through; interface ``c``
    (``TechnicAxleHole``) at the centre. Part number 3713 (BrickLink).

    Estimated: barrel 6.0 mm, flange 7.2 x 1.0 mm, length 7.8 mm.
    """

    def __init__(self, color: str = "light_bluish_gray"):
        super().__init__()
        self.part_number = BUSH_PARTS["full"]
        h = TECHNIC.pin_half / 2.0
        _revolve(self, [(0.0, -h), (R_COLLAR, -h), (R_COLLAR, h - 1.0), (TECHNIC.beam_width / 2.0, h - 1.0),
                        (TECHNIC.beam_width / 2.0, h), (0.0, h)])
        _axle_hole_part(self, -h, h, [("c", 0.0)])
        self.paint(color)


@part(category="LEGO Technic/Axles", name="Technic half bush", standard="Technic system: axle bush")
class TechnicHalfBush(Part):
    """Half bush: a 7.2 x 3.6 mm disc (half a grid unit) with a cross hole and
    a shallow 90 degree groove round its rim, as on the smooth half bush;
    interface ``c`` at the centre. Part number 32123 (BrickLink).

    Estimated: groove 0.6 mm deep.
    """

    def __init__(self, color: str = "light_bluish_gray"):
        super().__init__()
        self.part_number = BUSH_PARTS["half"]
        r, h, g = TECHNIC.beam_width / 2.0, TECHNIC.thin_thickness / 2.0, 0.6
        _revolve(self, [(0.0, -h), (r, -h), (r, -g), (r - g, 0.0), (r, g), (r, h), (0.0, h)])
        _axle_hole_part(self, -h, h, [("c", 0.0)])
        self.paint(color)


@part(category="LEGO Technic/Connectors", name="Technic axle connector 2L",
      standard="Technic system: axle joiner")
class TechnicAxleConnector(Part):
    """Smooth axle connector (joiner), two grid units: a 7.2 mm cylinder
    15.6 mm long (centred) with a cross hole through; interfaces ``u0`` (z =
    -4) and ``u1`` (+4). Part number 59443 (BrickLink).

    Estimated: outer diameter 7.2 mm, length 15.6 mm.
    """

    def __init__(self, color: str = "light_bluish_gray"):
        super().__init__()
        self.part_number = AXLE_CONNECTOR_PARTS["smooth_2l"]
        h = TECHNIC.pin_half
        disc = Circle(Point(Sketch(self.xy()), 0.0, 0.0), TECHNIC.beam_width / 2.0)
        self.add_operation(Extrusion(disc, h, -h))
        _axle_hole_part(self, -h, h, [("u0", -P / 2.0), ("u1", P / 2.0)])
        self.paint(color)


@part(
    category="LEGO Technic/Connectors",
    name="Technic axle and pin connector (angled)",
    standard="Technic system: connectors #1-#6",
    configurations={f"#{k}": dict(number=k) for k in ANGLE_CONNECTORS},
)
class TechnicAngleConnector(Part):
    """Axle and pin connector #1-#6: a hub with a round pin hole along Z
    (interface ``hub``, ``TechnicHole``) and one (#1) or two axle legs in the
    XY plane, the second leg at 180 / 157.5 / 135 / 112.5 / 90 deg (#2-#6)
    from the first (along +X). Each leg ends in an 8 mm deep axle socket;
    interfaces ``leg0`` / ``leg1`` (``TechnicAxleHole``, +Z pointing out of
    the leg) sit at the socket's unit centre, 8 mm from the hub axis, so an
    axle inserted there lies on the 8 mm grid. Part numbers 32013, 32034,
    32016, 32192, 32015, 32014 (BrickLink).

    Estimated: hub and leg diameter 7.2 mm, leg end 11.6 mm from the hub axis.
    """

    LEG_END: ClassVar[float] = 11.6

    def __init__(self, number: Num(min=1, max=6, step=1, integer=True, unit=None) = 1,
                 color: str = "light_bluish_gray"):
        super().__init__()
        if number not in ANGLE_CONNECTORS:
            raise ValueError(f"TechnicAngleConnector: number must be 1..6, got {number!r}")
        self.number = int(number)
        angle, self.part_number = ANGLE_CONNECTORS[self.number]
        self.leg_angles = [0.0] if angle is None else [0.0, float(angle)]
        r = TECHNIC.beam_width / 2.0
        hub = Circle(Point(Sketch(self.xy()), 0.0, 0.0), r)
        self.add_operation(Extrusion(hub, r, -r))
        planes = []
        for a in self.leg_angles:
            n = (math.cos(math.radians(a)), math.sin(math.radians(a)), 0.0)
            plane = lambda n=n: plane_from_normal(self, (0.0, 0.0, 0.0), n, (0.0, 0.0, 1.0))  # noqa: E731
            planes.append((a, n, plane))
            leg = Circle(Point(Sketch(plane()), 0.0, 0.0), r)
            self.add_operation(Extrusion(leg, self.LEG_END, 0.0))
        cut_pin_holes(self, self.xy, [(0.0, 0.0)], -r, r)
        hub_anchor = self.add_anchor(make_anchor("hub", (0.0, 0.0, 0.0)))
        self.add_interface(TechnicHole(depth=2 * r), hub_anchor)
        for k, (a, n, plane) in enumerate(planes):
            cut_axle_holes(self, plane, [(0.0, 0.0)], self.LEG_END - P, self.LEG_END)
            anchor = self.add_anchor(make_anchor(
                f"leg{k}", (P * n[0], P * n[1], 0.0), z_axis=n, x_axis=(0.0, 0.0, 1.0)))
            self.add_interface(TechnicAxleHole(depth=P), anchor)
        self.paint(color)
