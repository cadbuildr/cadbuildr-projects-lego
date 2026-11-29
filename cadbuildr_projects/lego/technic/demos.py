"""Technic demo mechanisms built only from interfaces (``connect``).

* :class:`FourBarLinkage` -- a Grashof crank-rocker of thick beams on
  frictionless pins; the closing pin is a loop the interface solver checks.
* :class:`WormGearTrain` -- a worm drives a 24t gear, then 8t:24t and 8t:40t
  stages (1 : 360), axles in two parallel beams, coupled by GearRelations.
"""

from __future__ import annotations

import math
from typing import ClassVar, Tuple

import numpy as np
from cadbuildr.foundation.checks import issue
from cadbuildr.foundation.library import Num, assembly
from cadbuildr.foundation.math_utils import quaternion_inverse, quaternion_rotate_vector, tf_relative_to_frame

from .beams import TechnicBeam
from .constants import TECHNIC
from .gears import TechnicSpurGear, TechnicWormGear
from .mesh import TechnicAssembly, spur_mesh_angle
from .pins import TechnicAxle, TechnicPin

__all__ = ["FourBarLinkage", "WormGearTrain", "four_bar_positions"]

P = TECHNIC.pitch


def four_bar_positions(ground: int, crank: int, coupler: int, rocker: int,
                       crank_angle: float) -> Tuple[np.ndarray, np.ndarray]:
    """Joint positions (mm) A (crank tip) and B (rocker tip) of a four-bar
    with link lengths in grid units, ground pivots at (0, 0) and
    (ground * 8, 0), crank at ``crank_angle`` (rad); open branch (B above the
    line A-D). Raises ``ValueError`` when the loop cannot close."""
    a, b, c, d = (v * P for v in (crank, coupler, rocker, ground))
    A = np.array([a * math.cos(crank_angle), a * math.sin(crank_angle)])
    D = np.array([d, 0.0])
    AD = D - A
    L = float(np.linalg.norm(AD))
    if L > b + c or L < abs(b - c):
        raise ValueError(f"four-bar does not close at crank angle {math.degrees(crank_angle):.1f} deg")
    x = (b * b - c * c + L * L) / (2 * L)
    h = math.sqrt(max(b * b - x * x, 0.0))
    u = AD / L
    n = np.array([-u[1], u[0]])
    B = A + x * u + h * n
    return A, B


@assembly(
    category="LEGO Technic/Demos",
    name="Technic four-bar linkage",
    configurations={"crank 0 deg": dict(crank_angle=0.0), "crank 90 deg": dict(crank_angle=90.0)},
)
class FourBarLinkage(TechnicAssembly):
    """Crank-rocker four-bar: ground beam 1 x 9 (pivots 7 units apart), crank
    1 x 3 (2 units), coupler 1 x 7 (6 units), rocker 1 x 5 (4 units),
    joined by four frictionless 2L pins on the 8 mm grid. Layers: ground at
    z = 0, crank and rocker at z = 8, coupler at z = 16. Grashof: s + l = 2 +
    7 <= p + q = 6 + 4, so the crank turns fully. The coupler and rocker
    angles are solved for ``crank_angle`` (deg); the last pin closes the loop
    and ``connect`` verifies it within 0.001 mm.
    """

    GROUND: ClassVar[int] = 7
    CRANK: ClassVar[int] = 2
    COUPLER: ClassVar[int] = 6
    ROCKER: ClassVar[int] = 4

    def __init__(self, crank_angle: Num(min=-180, max=180, step=1, unit="deg") = 30.0):
        super().__init__()
        th = math.radians(float(crank_angle))
        A, B = four_bar_positions(self.GROUND, self.CRANK, self.COUPLER, self.ROCKER, th)
        D = np.array([self.GROUND * P, 0.0])
        phi = math.atan2(B[1] - A[1], B[0] - A[0])
        psi = math.atan2(B[1] - D[1], B[0] - D[0])
        ground = TechnicBeam(self.GROUND + 2, color="dark_bluish_gray")
        crank = TechnicBeam(self.CRANK + 1, color="bright_red")
        coupler = TechnicBeam(self.COUPLER + 1, color="bright_yellow")
        rocker = TechnicBeam(self.ROCKER + 1, color="bright_blue")
        pins = [TechnicPin(2, friction=False) for _ in range(4)]
        self.ground(ground)
        self.connect(ground.hole(0), pins[0].interface("b"))
        crank_joint = self.connect(pins[0].interface("a"), crank.hole(0), angle=th).joint
        self.connect(crank.hole(-1), pins[1].interface("b"))
        self.connect(pins[1].interface("a"), coupler.hole(0), angle=phi - th)
        self.connect(ground.hole(self.GROUND), pins[2].interface("b"))
        self.connect(pins[2].interface("a"), rocker.hole(0), angle=psi)
        self.connect(rocker.hole(-1), pins[3].interface("b"))
        self.connect(pins[3].interface("a"), coupler.hole(-1))  # closes the loop
        for name, value in (("links", (ground, crank, coupler, rocker)), ("pins", pins), ("crank_joint", crank_joint),
                            ("crank_angle", float(crank_angle)), ("coupler_angle", math.degrees(phi)),
                            ("rocker_angle", math.degrees(psi))):
            object.__setattr__(self, name, value)

    def __checks__(self):
        s, l = sorted([self.GROUND, self.CRANK, self.COUPLER, self.ROCKER])[::3]
        p_q = self.GROUND + self.CRANK + self.COUPLER + self.ROCKER - s - l
        out = super().__checks__()
        if s + l > p_q:
            out.append(issue("warning", "technic.non_grashof", "no link can turn fully (s + l > p + q)."))
        return out


@assembly(category="LEGO Technic/Demos", name="Technic worm gear train")
class WormGearTrain(TechnicAssembly):
    """Worm reduction: a worm (on a cross axle along Y) drives a 24t gear;
    an 8t on the same axle drives a 24t, whose axle's 8t drives a 40t:
    1/24 x 8/24 x 8/40 = 1 : 360.

    Chassis: two 1 x 9 beams 32 mm apart (z = 0 and z = 32), axles 5 along
    Z in holes h0, h2 and h5 (centre distances 16 mm = 8t + 24t and 24 mm =
    8t + 40t, on the 8 mm grid). The worm axle (axle 6 along Y) turns in two
    1 x 3 beams at x = -16 mm (worm + 24t = 4 + 12 mm), z = 16 mm. Gears sit
    at mid-plane heights 8 (8t / 24t), 16 (worm wheel) and 24 mm (8t / 40t).
    Each axle turns in round holes (revolute); ``GearRelation``\\ s couple
    them, phased so a tooth sits in a gap at every mesh. ``worm_angle``
    (rad) turns the input.
    """

    def __init__(self, worm_angle: Num(min=-6.3, max=6.3, step=0.1, unit="rad") = 0.0):
        super().__init__()
        plate_a, plate_b = TechnicBeam(9), TechnicBeam(9)
        axles = [TechnicAxle(5) for _ in range(3)]
        holes = (0, 2, 5)
        a1 = math.pi / 24  # a 24t gap faces the worm (-X)
        a2 = spur_mesh_angle(8, 24, 0.0, a1)
        a3 = spur_mesh_angle(8, 40, 0.0, a2)
        angles = (a1, a2, a3)
        self.ground(plate_a)
        joints = []
        for k, (axle, h, a) in enumerate(zip(axles, holes, angles)):
            joints.append(self.connect(plate_a.hole(h), axle.unit(0), angle=a).joint)
            if k == 0:
                self.connect(axle.unit(4), plate_b.hole(h), angle=-a)
            else:
                self.connect(axle.unit(4), plate_b.hole(h))  # loop: checks the hole spacing
        g8a, wheel = TechnicSpurGear(8), TechnicSpurGear(24)
        g24, g8b = TechnicSpurGear(24), TechnicSpurGear(8)
        g40 = TechnicSpurGear(40)
        for gear, axle, unit in ((g8a, axles[0], 1), (wheel, axles[0], 2),
                                 (g24, axles[1], 1), (g8b, axles[1], 3), (g40, axles[2], 3)):
            self.connect(axle.unit(unit), gear.interface("axis"))
        # Worm on its own axle along +Y, in two bearing beams.
        blocks = [TechnicBeam(3, color="dark_bluish_gray") for _ in range(2)]
        worm_axle, worm = TechnicAxle(6), TechnicWormGear()
        x_w, z_w = -(wheel.pitch_radius + worm.pitch_radius), 2 * P
        y_end = 2.5 * P
        self.ground(blocks[0].anchor("h1"), at=(x_w, -y_end, z_w), z_axis=(0.0, 1.0, 0.0), x_axis=(0.0, 0.0, -1.0))
        self.ground(blocks[1].anchor("h1"), at=(x_w, y_end, z_w), z_axis=(0.0, 1.0, 0.0), x_axis=(0.0, 0.0, -1.0))
        worm_joint = self.connect(blocks[0].hole(1), worm_axle.unit(0)).joint
        self.connect(worm_axle.unit(5), blocks[1].hole(1))
        self.connect(worm_axle.unit(2), worm.interface("u0"))
        # Phase the worm: its thread must cross the contact line (y = 0) on
        # the side facing the wheel (+X).
        t, q = tf_relative_to_frame(worm.frame, self.frame)
        local = quaternion_rotate_vector(quaternion_inverse(q), [1.0, 0.0, 0.0])
        beta = math.atan2(local[1], local[0])
        z_contact = float(quaternion_rotate_vector(quaternion_inverse(q), [-t[0], -t[1], -t[2]])[2])
        delta = beta - 2 * math.pi * (z_contact - worm.thread_axial_position(0.0)) / worm.lead
        axis_world = quaternion_rotate_vector(q, [0.0, 0.0, 1.0])
        worm_joint.set_angle(math.remainder(delta, 2 * math.pi) + float(worm_angle))
        # A right-hand worm turned +a about +Y moves its contact teeth along
        # -Y: the wheel (axis +Z, contact on -X) turns +a / 24.
        self.mesh(worm, wheel, worm_joint, joints[0], kind="worm", reverse=axis_world[1] < 0)
        self.mesh(g8a, g24, joints[0], joints[1])
        self.mesh(g8b, g40, joints[1], joints[2])
        for name, value in (("plates", (plate_a, plate_b)), ("axles", axles), ("gears", (g8a, wheel, g24, g8b, g40)),
                            ("worm", worm), ("worm_joint", worm_joint), ("axle_joints", joints)):
            object.__setattr__(self, name, value)

    @property
    def ratio(self) -> float:
        return (1 / 24) * (8 / 24) * (8 / 40)
