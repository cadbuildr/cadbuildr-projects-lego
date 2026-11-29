"""Technic system dimensions (mm) and part-number references.

The Technic system is a grid: holes sit on the 8.0 mm stud pitch, beams are
7.2 mm wide (8.0 mm less 0.8 mm play between neighbours), and gears are
module 1, so a pair of gears meshes at ``(z1 + z2) / 2`` mm, a whole or half
number of studs for the common tooth counts (8 + 24 -> 16 mm = 2 studs).

Sources (community references, no LEGO drawings or meshes are used):

* LDraw parts library units, 1 LDU = 0.4 mm: stud pitch 20 LDU = 8.0 mm,
  brick 24 LDU = 9.6 mm, plate 8 LDU = 3.2 mm, axle lengths n x 20 LDU
  (https://www.ldraw.org/article/218.html).
* Brick and stud sizes: C. Bartneck, "LEGO Brick Dimensions and
  Measurements" (https://www.bartneck.de/?p=4175).
* Pin hole 4.8 mm, axle about 4.75 mm: Eurobricks "LEGO pin and axle
  standard" (https://www.eurobricks.com/forum/forums/topic/75308-lego-pin-and-axle-standard);
  pin collar / counterbore 6.2 mm: New Elementary, "Nexo-gon Technic
  connection" (https://www.newelementary.com/2017/04/nexogon-technic-connection.html);
  axle cross arms 1.8 mm (4.5 LDU) measured: LDraw forum thread
  https://forums.ldraw.org/printthread.php?tid=11994.
* Beam width 7.2 mm (8.0 mm pitch less 0.8 mm play) and counterbore depth
  0.8 mm: the community dimension tables quoted above.
* Gears: module 1 (pitch diameter in mm = tooth count), 20 degree pressure
  angle, ISO 53 basic rack; spacing rules from Sariel's gears tutorial
  (https://sariel.pl/2009/09/gears-tutorial/).
* Part numbers: BrickLink catalogue and BrickArchitect part pages
  (https://brickarchitect.com/parts/category-157 for beams).

Estimated values are listed in each part's docstring under ``Estimated:``.
Part numbers below are BrickLink catalogue numbers; they are metadata only
(the item names in this package are generic).
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class TechnicDimensions:
    pitch: float = 8.0  # stud / hole pitch (LDraw 20 LDU)
    beam_width: float = 7.2  # studless beam width and thickness
    thin_thickness: float = 3.6  # thin (half) beam thickness. Estimated: half of 7.2
    hole_d: float = 4.8  # pin hole
    counterbore_d: float = 6.2  # pin-hole counterbore on each face
    counterbore_depth: float = 0.8
    axle_cross: float = 4.8  # axle hole cross, tip to tip
    axle_d: float = 4.75  # axle cross tip to tip (slightly under the hole)
    axle_arm: float = 1.8  # width of each cross arm (axle and hole)
    brick_height: float = 9.6  # LDraw 24 LDU
    plate_height: float = 3.2  # LDraw 8 LDU
    brick_width: float = 7.8  # 1-stud brick: pitch less 0.2 mm play
    brick_hole_z: float = 5.8  # Technic brick hole axis above the brick base. Estimated
    module: float = 1.0  # gear module (pitch diameter = teeth)
    # Pins: each half is one 8 mm grid unit less 0.2 mm, a collar sits in the
    # 0.8 mm gap between beams and 0.4 mm into each counterbore. Estimated.
    pin_half: float = 7.8
    pin_collar_d: float = 6.0
    pin_collar_w: float = 1.6
    pin_slot_w: float = 0.8  # end slits. Estimated
    pin_slot_depth: float = 3.4  # Estimated


TECHNIC = TechnicDimensions()


def grid_distance_ok(distance: float, tol: float = 0.05) -> bool:
    """True when ``distance`` (mm) is reachable on the Technic half-stud
    lattice: ``4 * sqrt(i^2 + j^2)`` for integers i, j (straight runs of half
    studs, and diagonals such as the 3-4-5 triangle)."""
    q = (distance / (TECHNIC.pitch / 2.0)) ** 2
    n = round(q)
    if abs(q - n) > 2 * tol:  # q is a sum of two squares when on the grid
        return False
    if abs(math.sqrt(n) * TECHNIC.pitch / 2.0 - distance) > tol:
        return False
    for i in range(int(math.isqrt(n)) + 1):
        j2 = n - i * i
        j = math.isqrt(j2)
        if j * j == j2:
            return True
    return False


def bricklink_url(part_number: str) -> str:
    return f"https://www.bricklink.com/v2/catalog/catalogitem.page?P={part_number}"


# Thick (studless) beams by hole count: BrickLink numbers of production parts.
BEAM_PARTS = {
    2: "43857",
    3: "32523",
    5: "32316",
    7: "32524",
    9: "40490",
    11: "32525",
    13: "41239",
    15: "32278",
}

# Thin (half-width) beams by hole count (axle holes at the ends where the
# production part has them).
THIN_BEAM_PARTS = {
    2: "41677",  # thin 1 x 2, axle holes
    3: "6632",  # thin 1 x 3, axle holes
    4: "32449",  # thin 1 x 4, axle holes
    5: "11478",  # thin 1 x 5, axle holes
    6: "32063",  # thin 1 x 6
    7: "32065",  # thin 1 x 7, axle holes
}

# Bent beams: (arm_a holes, arm_b holes, bend angle deg) -> BrickLink number.
# Arms share the bend hole.
BENT_BEAM_PARTS = {
    (3, 5, 90.0): "32526",  # 3 x 5 L-shape
    (2, 4, 90.0): "32140",  # 2 x 4 L-shape
    (4, 4, 53.13): "32348",  # 1 x 7 bent (4-4)
    (6, 4, 53.13): "6629",  # 1 x 9 bent (6-4)
    (7, 3, 53.13): "32271",  # 1 x 9 bent (7-3)
}

# Studded Technic bricks 1 x N with N - 1 holes.
BRICK_PARTS = {
    2: "3700",
    4: "3701",
    6: "3894",
    8: "3702",
    10: "2730",
    12: "3895",
    14: "32018",
    16: "3703",
}

PIN_PARTS = {
    ("pin", True): "2780",  # pin with friction ridges
    ("pin", False): "3673",  # pin without friction ridges
    ("pin3", True): "6558",  # 3L pin with friction ridges
    ("pin3", False): "32556",  # 3L pin without friction
    ("pin_axle", True): "43093",  # axle 1L with pin, friction
    ("pin_axle", False): "3749",  # axle pin without friction
    ("half_pin", False): "4274",  # 1/2 pin
    ("towball", True): "6628",  # towball pin with friction
}

AXLE_PARTS = {
    2: "32062",
    3: "4519",
    4: "3705",
    5: "32073",
    6: "3706",
    7: "44294",
    8: "3707",
    9: "60485",
    10: "3737",
    11: "23948",
    12: "3708",
}

AXLE_STOP_PARTS = {3: "24316", 4: "87083", 5: "15462", 8: "55013"}

BUSH_PARTS = {"full": "3713", "half": "32123"}

AXLE_CONNECTOR_PARTS = {"smooth_2l": "59443"}

# Axle and pin connectors #1-#6: (angle between the axle legs deg, BrickLink).
ANGLE_CONNECTORS = {
    1: (None, "32013"),  # one axle leg
    2: (180.0, "32034"),
    3: (157.5, "32016"),
    4: (135.0, "32192"),
    5: (112.5, "32015"),
    6: (90.0, "32014"),
}

SPUR_GEAR_PARTS = {8: "10928", 16: "94925", 24: "3648", 40: "3649"}
BEVEL_GEAR_PARTS = {12: "6589", 20: "32198"}
DOUBLE_BEVEL_GEAR_PARTS = {12: "32270", 20: "32269", 28: "46372", 36: "32498"}
CROWN_GEAR_PARTS = {24: "3650"}
WORM_GEAR_PART = "4716"
TURNTABLE_PART = "48452"  # large turntable, type 2 (top 48168)

FRAME_PARTS = {(5, 7): "64179", (5, 11): "64178"}
