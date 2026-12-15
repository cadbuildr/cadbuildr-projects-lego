"""LEGO-like minifigure: hips, two legs, torso, two arms with hands, head.

Sizes sit on the brick module of :mod:`.constants` (8 mm stud pitch,
9.6 mm brick, 4.8 mm studs): the figure is 2 studs wide and 1 deep, its
feet carry anti-stud holes on the stud pitch, the neck and the head top are
studs, and it stands about 4 bricks tall. Part proportions are approximate
measurements of a real minifigure (rounded to 0.1 mm), named in
:data:`MINIFIG`; the hand clip grips a 3.2 mm bar, the LEGO bar size.

Frames: +Z up, the figure faces -Y, +X is its left. Placement is
interfaces + ``connect`` only:

* torso ``waist`` / hips ``waist`` (``PlaneFace``): rigid;
* legs on the hip pins, arms on the shoulder pins (``PivotHole`` on
  ``PivotPin``): revolute, the pose angles (deg, positive swings forward);
* each hand on its forearm's wrist face (``PlaneFace``): rigid, so the hand
  follows the arm;
* head on the neck stud (``PivotHole`` on ``PivotPin``, axis +Z): revolute,
  ``head_turn`` (deg, positive turns to the figure's left).

The assembly origin is the soles' plane under the hips, with a ``bottom``
anchor (+Z down, like :class:`LegoBrick`), so ``StudInterface.on_top_of``
stands a figure on a brick: ``at=(n, k + 0.5)`` puts the feet on a stud pair.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from cadbuildr.foundation import (
    Assembly,
    Axis,
    Circle,
    Extrusion,
    Lathe,
    Line,
    Part,
    Point,
    Rectangle,
    Sketch,
    anchor_plane,
    make_anchor,
)
from cadbuildr.foundation.interfaces import PivotHole, PivotPin, PlaneFace

from .constants import LEGO_DIMENSIONS

__all__ = [
    "MINIFIG",
    "MINIFIG_POSES",
    "Minifig",
    "MinifigArm",
    "MinifigHand",
    "MinifigHead",
    "MinifigHips",
    "MinifigLeg",
    "MinifigTorso",
]


@dataclass(frozen=True)
class MinifigDimensions:
    width: float = (
        2 * LEGO_DIMENSIONS.stud_pitch - LEGO_DIMENSIONS.clearance
    )  # 15.8, hips / torso bottom
    depth: float = 7.8  # torso and leg depth (Y)
    leg_w: float = LEGO_DIMENSIONS.stud_pitch - 0.4  # 7.6, each leg
    leg_h: float = 12.0  # sole to hip axis
    foot_l: float = 9.6  # sole length (Y), the toes reach forward
    foot_h: float = 3.2  # one plate
    hip_r: float = 3.0  # rounded leg top about the hip axis
    hips_h: float = 3.0  # hip block above the hip axis
    torso_h: float = 12.0
    torso_top_w: float = 12.0  # torso is a trapezoid seen from the front
    shoulder_drop: float = 3.0  # shoulder axis below the torso top
    arm_w: float = 3.6  # along X
    shoulder_gap: float = 0.2  # arm inner face to the torso's widest side
    upper_arm: float = 6.5  # shoulder axis to the top of the forearm
    forearm: float = 4.5  # forearm reach in front of the upper arm
    wrist_d: float = 2.2  # wrist stub between forearm and hand
    wrist_l: float = 1.0
    hand_bar: float = 3.2  # LEGO bar diameter the hand clips on
    hand_wall: float = 1.0
    hand_h: float = 3.0
    head_d: float = 9.6
    head_h: float = 9.0
    edge: float = 1.0  # head rim chamfer
    pin_d: float = 3.2  # hip / shoulder pins


MINIFIG = MinifigDimensions()
D = MINIFIG
STUD_R = LEGO_DIMENSIONS.stud_diameter / 2.0
STUD_H = LEGO_DIMENSIONS.stud_height
#: Half gap between the legs: puts each leg's centre on a stud (pitch / 2).
HIP_GAP = (LEGO_DIMENSIONS.stud_pitch - MINIFIG.leg_w) / 2
#: Shoulder axis X offset: the arm's inner face clears the torso's widest
#: (bottom) side, so a hanging or swung arm never cuts into the torso.
SHOULDER_X = MINIFIG.width / 2 + MINIFIG.shoulder_gap
#: In-plane X of every pivot anchor (pins and holes alike), so the revolute
#: flip turns a hole onto its pin without turning the limb upside down.
UP = (0.0, 0.0, 1.0)
#: Named poses (``Minifig(**MINIFIG_POSES[name])``), in degrees. ``march``
#: keeps the left foot planted on the studs and lifts the right leg forward
#: (a leg swung less than ~36 deg forward or ~50 deg back would dip its heel
#: or toe below the soles' plane, into the brick), arms swung opposite.
MINIFIG_POSES = {
    "stand": {},
    "wave": dict(right_arm=120, head_turn=25),
    "march": dict(left_arm=45, right_arm=-40, right_leg=45, head_turn=-30),
}
#: Colours: classic yellow skin, a red torso, blue legs.
SKIN, SHIRT, TROUSERS = "bright_yellow", "bright_red", "bright_blue"


def _poly(sketch: Sketch, pts):
    sketch.pencil.move_to(*pts[0])
    for x, y in pts[1:]:
        sketch.pencil.line_to(x, y)
    return sketch.pencil.close()


class MinifigHips(Part):
    """Hip block with the two hip pins (axis X) and the waist face on top."""

    def __init__(self, color: str = TROUSERS):
        super().__init__()
        xy = self.xy()
        block = Rectangle.from_center_and_sides(
            Point(Sketch(xy), 0, 0), D.width, D.depth
        )
        # block above the legs' rounded tops, so the legs swing clear
        self.add_operation(Extrusion(block, D.hip_r, D.hip_r + D.hips_h))
        for side in (1, -1):  # +1 = figure's left (+X)
            pin = self.add_anchor(
                make_anchor(
                    f"hip_{'l' if side > 0 else 'r'}",
                    (side * HIP_GAP, 0.0, 0.0),
                    z_axis=(side, 0, 0),
                    x_axis=UP,
                )
            )
            self.add_interface(PivotPin(d=D.pin_d), pin)
        self.add_interface(
            PlaneFace(name="waist"),
            self.add_anchor(make_anchor("waist", (0.0, 0.0, D.hip_r + D.hips_h))),
        )
        self.add_anchor(make_anchor("feet", (0.0, 0.0, -D.leg_h)))
        self.paint(color)


class MinifigLeg(Part):
    """One leg: rounded top about the hip axis, straight shin, foot with an
    anti-stud hole on the stud under the hip. ``side`` +1 = left (+X)."""

    def __init__(self, side: int = 1, color: str = TROUSERS):
        super().__init__()
        s = 1 if side > 0 else -1
        yz = self.yz()
        # side profile (y, z): toes forward (-Y), sole at z = -leg_h
        prof = [
            (D.depth / 2, -D.leg_h),
            (D.depth / 2 - D.foot_l, -D.leg_h),
            (D.depth / 2 - D.foot_l, -D.leg_h + D.foot_h),
            (-D.depth / 2, -D.leg_h + D.foot_h),
            (-D.depth / 2, 0.0),
            (D.depth / 2, 0.0),
        ]
        x0, x1 = sorted((0.0, s * D.leg_w))
        self.add_operation(Extrusion(_poly(Sketch(yz), prof), x0, x1))
        self.add_operation(Extrusion(Circle(Point(Sketch(yz), 0, 0), D.hip_r), x0, x1))
        xy = self.xy()
        hole = Circle(
            Point(Sketch(xy), s * D.leg_w / 2, 0.0),
            STUD_R + LEGO_DIMENSIONS.clearance / 2,
        )
        self.add_operation(
            Extrusion(hole, -D.leg_h - 0.1, -D.leg_h + STUD_H + 0.3, cut=True)
        )
        self.add_interface(
            PivotHole(d=D.pin_d),
            self.add_anchor(
                make_anchor("hip", (0.0, 0.0, 0.0), z_axis=(-s, 0, 0), x_axis=UP)
            ),
        )
        self.paint(color)


class MinifigTorso(Part):
    """Trapezoid torso with the neck stud and the two shoulder pins."""

    def __init__(self, color: str = SHIRT):
        super().__init__()
        xz = self.xz()
        wb, wt, h = D.width, D.torso_top_w, D.torso_h
        front = _poly(
            Sketch(xz), [(-wb / 2, 0), (wb / 2, 0), (wt / 2, h), (-wt / 2, h)]
        )
        self.add_operation(Extrusion(front, -D.depth / 2, D.depth / 2))
        neck = Circle(Point(Sketch(self.xy()), 0, 0), STUD_R)
        self.add_operation(Extrusion(neck, h - 0.01, h + STUD_H))
        zs = h - D.shoulder_drop
        xs = (
            wt / 2 + (wb - wt) / 2 * D.shoulder_drop / h
        )  # torso side at shoulder height
        for side in (1, -1):
            # shoulder pin: from inside the torso side out to the arm face
            x0, x1 = sorted((side * (xs - 0.5), side * SHOULDER_X))
            pin_disc = Circle(Point(Sketch(self.yz()), 0.0, zs), D.pin_d / 2)
            self.add_operation(Extrusion(pin_disc, x0, x1))
            pin = self.add_anchor(
                make_anchor(
                    f"shoulder_{'l' if side > 0 else 'r'}",
                    (side * SHOULDER_X, 0.0, zs),
                    z_axis=(side, 0, 0),
                    x_axis=UP,
                )
            )
            self.add_interface(PivotPin(d=D.pin_d), pin)
        self.add_interface(
            PivotPin(d=2 * STUD_R), self.add_anchor(make_anchor("neck", (0.0, 0.0, h)))
        )
        self.add_interface(
            PlaneFace(name="waist"),
            self.add_anchor(make_anchor("waist", (0.0, 0.0, 0.0), z_down=True)),
        )
        self.paint(color)


def arm_profile():
    """Side profile (y, z) of an arm, shoulder axis at the origin: the upper
    arm hangs down, the forearm reaches forward (-Y) from the elbow. A simple
    (non self-intersecting) L, so the extrusion is a valid solid."""
    a, w = D.arm_w / 2, D.arm_w
    tip = -(a + D.forearm)
    return [
        (a, 0.0),
        (a, -D.upper_arm - w),
        (tip, -D.upper_arm - w),
        (tip, -D.upper_arm),
        (-a, -D.upper_arm),
        (-a, 0.0),
    ]


#: Wrist (forearm end face centre) in the arm frame, x measured outward.
WRIST = (D.arm_w / 2, -(D.arm_w / 2 + D.forearm), -D.upper_arm - D.arm_w / 2)


class MinifigArm(Part):
    """Arm bent forward at the elbow: pivot bore on the shoulder axis, a
    ``wrist`` face at the forearm end for the hand. ``side`` +1 = left (+X)."""

    def __init__(self, side: int = 1, color: str = SHIRT):
        super().__init__()
        s = 1 if side > 0 else -1
        x0, x1 = sorted((0.0, s * D.arm_w))
        self.add_operation(Extrusion(_poly(Sketch(self.yz()), arm_profile()), x0, x1))
        # rounded shoulder about the pivot axis
        boss = Circle(Point(Sketch(self.yz()), 0, 0), D.arm_w / 2)
        self.add_operation(Extrusion(boss, x0, x1))
        self.add_interface(
            PivotHole(d=D.pin_d),
            self.add_anchor(
                make_anchor("shoulder", (0.0, 0.0, 0.0), z_axis=(-s, 0, 0), x_axis=UP)
            ),
        )
        wx, wy, wz = WRIST
        self.add_interface(
            PlaneFace(name="wrist"),
            self.add_anchor(
                make_anchor("wrist", (s * wx, wy, wz), z_axis=(0, -1, 0), x_axis=UP)
            ),
        )
        self.paint(color)


class MinifigHand(Part):
    """C-clip hand gripping a 3.2 mm bar (axis along the forearm's up), on a
    short wrist stub. Origin = the wrist face; the clip opens forward. The
    clip is wider than the arm, so it sits flush with the arm's inner face
    and overhangs outward (``side`` +1 = left, +X): a swung-back hand then
    passes beside the hips instead of through them."""

    def __init__(self, side: int = 1, color: str = SKIN):
        super().__init__()
        s = 1 if side > 0 else -1
        ro, ri = D.hand_bar / 2 + D.hand_wall, D.hand_bar / 2
        cx = s * (ro - D.arm_w / 2)  # inner side flush with the arm's
        # wrist stub along -Y from the wrist face
        stub = Circle(Point(Sketch(self.xz()), 0, 0), D.wrist_d / 2)
        self.add_operation(Extrusion(stub, 0.0, D.wrist_l))
        cy = -(D.wrist_l + ro - 0.3)  # ring overlaps the stub end
        z0, z1 = -D.hand_h / 2, D.hand_h / 2
        ring = Circle(Point(Sketch(self.xy()), cx, cy), ro)
        self.add_operation(Extrusion(ring, z0, z1))
        bore = Circle(Point(Sketch(self.xy()), cx, cy), ri)
        self.add_operation(Extrusion(bore, z0 - 0.1, z1 + 0.1, cut=True))
        slot = Rectangle.from_center_and_sides(
            Point(Sketch(self.xy()), cx, cy - ro), 0.6 * D.hand_bar, 2 * D.hand_wall
        )
        self.add_operation(Extrusion(slot, z0 - 0.1, z1 + 0.1, cut=True))
        self.add_interface(
            PlaneFace(name="wrist"),
            self.add_anchor(
                make_anchor("wrist", (0.0, 0.0, 0.0), z_axis=(0, 1, 0), x_axis=UP)
            ),
        )
        self.add_anchor(make_anchor("bar", (cx, cy, 0.0)))
        self.paint(color)


class MinifigHead(Part):
    """Head: a cylinder with chamfered rims (the real part is rounded there),
    a stud on top, a socket for the neck stud and two engraved eyes."""

    def __init__(self, color: str = SKIN):
        super().__init__()
        r, h, e = D.head_d / 2, D.head_h, D.edge
        sk = Sketch(self.xz())
        prof = [
            (0, 0),
            (r - e, 0),
            (r, e),
            (r, h - e),
            (r - e, h),
            (STUD_R, h),
            (STUD_R, h + STUD_H),
            (0, h + STUD_H),
        ]
        self.add_operation(
            Lathe(_poly(sk, prof), Axis(Line(Point(sk, 0, 0), Point(sk, 0, 1))))
        )
        sock = Circle(Point(Sketch(self.xy()), 0, 0), STUD_R + 0.1)
        self.add_operation(Extrusion(sock, -0.1, STUD_H, cut=True))
        for x in (-1.8, 1.8):
            eye = self.add_anchor(
                make_anchor(
                    f"eye_{'l' if x > 0 else 'r'}", (x, -r, 0.6 * h), z_axis=(0, -1, 0)
                )
            )
            self.add_operation(
                Extrusion(
                    Circle(Point(Sketch(anchor_plane(eye)), 0, 0), 0.6),
                    -0.6,
                    0.5,
                    cut=True,
                )
            )
        self.add_interface(
            PivotHole(d=2 * STUD_R),
            self.add_anchor(make_anchor("neck", (0.0, 0.0, 0.0), z_down=True)),
        )
        self.paint(color)


class Minifig(Assembly):
    """LEGO-like minifigure with pose inputs, standing on its soles' plane.

    Args:
        left_arm: left arm swing (deg, positive forward/up).
        right_arm: right arm swing (deg).
        left_leg: left leg swing (deg, positive forward).
        right_leg: right leg swing (deg).
        head_turn: head rotation (deg, positive to the figure's left).
        torso_color / legs_color / skin_color: LEGO colour names.
    """

    def __init__(
        self,
        left_arm: float = 0.0,
        right_arm: float = 0.0,
        left_leg: float = 0.0,
        right_leg: float = 0.0,
        head_turn: float = 0.0,
        torso_color: str = SHIRT,
        legs_color: str = TROUSERS,
        skin_color: str = SKIN,
    ):
        super().__init__()
        # revolute ``angle`` is in radians; a pin's +Z points out of the body
        # on each side, so the same forward swing is -angle on the left
        hips = MinifigHips(legs_color)
        self.ground(hips.anchor("feet"), at=(0.0, 0.0, 0.0))
        torso = MinifigTorso(torso_color)
        self.connect(torso.interface("waist"), hips.interface("waist"))
        for side, tag, leg_a, arm_a in (
            (1, "l", left_leg, left_arm),
            (-1, "r", right_leg, right_arm),
        ):
            leg = MinifigLeg(side, legs_color)
            self.connect(
                leg.interface("hip"),
                hips.interface(f"hip_{tag}"),
                angle=-side * math.radians(float(leg_a)),
            )
            arm = MinifigArm(side, torso_color)
            self.connect(
                arm.interface("shoulder"),
                torso.interface(f"shoulder_{tag}"),
                angle=-side * math.radians(float(arm_a)),
            )
            self.connect(
                MinifigHand(side, skin_color).interface("wrist"),
                arm.interface("wrist"),
            )
        head = MinifigHead(skin_color)
        self.connect(
            head.interface("neck"),
            torso.interface("neck"),
            angle=math.radians(float(head_turn)),
        )
        self.add_anchor(make_anchor("bottom", (0.0, 0.0, 0.0), z_down=True))
        self.add_anchor(make_anchor("seat", (0.0, 0.0, 0.0)))
        self.pose = dict(
            left_arm=left_arm,
            right_arm=right_arm,
            left_leg=left_leg,
            right_leg=right_leg,
            head_turn=head_turn,
        )
        self.height = D.leg_h + D.hip_r + D.hips_h + D.torso_h + D.head_h + STUD_H
