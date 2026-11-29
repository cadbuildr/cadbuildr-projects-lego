"""Technic beams, bricks, frames, pins, axles and connectors: hole pitch,
bounding boxes and interface joints (no kernel; extents from the DAG)."""

import math

import numpy as np
import pytest
from cadbuildr.foundation import Assembly
from cadbuildr.foundation.interfaces import IncompatibleInterfaces

from _technic_helpers import anchor_world, anchor_xyz, extent
from cadbuildr_projects.lego.technic import (
    TECHNIC,
    TechnicAngleConnector,
    TechnicAxle,
    TechnicAxleConnector,
    TechnicBeam,
    TechnicBentBeam,
    TechnicBrick,
    TechnicBush,
    TechnicFrame,
    TechnicHalfBush,
    TechnicHalfPin,
    TechnicPanelEnvelope,
    TechnicPin,
    TechnicPinWithAxle,
    TechnicThinBeam,
    TechnicTowballPin,
)

P = 8.0
W = 7.2


@pytest.mark.parametrize("n", range(2, 16))
def test_beam_hole_pitch_and_bounding_box(n):
    beam = TechnicBeam(n)
    for i in range(n):
        assert anchor_xyz(beam, f"h{i}") == pytest.approx([i * P, 0.0, 0.0])
    lo, hi = extent(beam)
    assert lo == pytest.approx([-W / 2, -W / 2, -W / 2])
    assert hi == pytest.approx([(n - 1) * P + W / 2, W / 2, W / 2])
    assert hi - lo == pytest.approx(beam.size)
    assert len(beam.interfaces) == n


def test_beam_holes_are_counterbored_pin_holes():
    beam = TechnicBeam(3)
    radii = sorted({round(c.radius.value, 3) for op in beam.operations if op.cut.value for c in op.shape})
    assert radii == pytest.approx([TECHNIC.hole_d / 2, TECHNIC.counterbore_d / 2])
    depths = sorted({round(abs(op.end.value - op.start.value), 3) for op in beam.operations if op.cut.value})
    assert depths == pytest.approx([TECHNIC.counterbore_depth, W])


def test_beam_part_numbers_and_non_production_check():
    assert TechnicBeam(15).part_number == "32278"
    assert TechnicBeam(3).part_number == "32523"
    assert TechnicBeam(15).__checks__() == []
    (info,) = TechnicBeam(4).__checks__()
    assert info["code"] == "technic.non_production_length" and info["severity"] == "info"


@pytest.mark.parametrize("bad", [1, 16, 2.5])
def test_beam_rejects_bad_length(bad):
    with pytest.raises(ValueError, match="TechnicBeam"):
        TechnicBeam(bad)


def test_thin_beam_half_thickness_and_axle_ends():
    beam = TechnicThinBeam(5)
    lo, hi = extent(beam)
    assert hi - lo == pytest.approx([4 * P + W, W, TECHNIC.thin_thickness])
    kinds = [beam.interface(f"h{i}").type.value for i in range(5)]
    assert kinds == ["TechnicAxleHole"] + ["TechnicHole"] * 3 + ["TechnicAxleHole"]
    assert beam.part_number == "11478"
    assert TechnicThinBeam(6).end_holes == "pin" and TechnicThinBeam(6).part_number == "32063"
    with pytest.raises(ValueError, match="end_holes"):
        TechnicThinBeam(3, end_holes="square")


@pytest.mark.parametrize(
    "a,b,angle,pn",
    [(3, 5, 90.0, "32526"), (4, 4, 53.13, "32348"), (7, 3, 53.13, "32271"), (6, 4, 53.13, "6629")],
)
def test_bent_beam_holes(a, b, angle, pn):
    beam = TechnicBentBeam(a, b, angle)
    assert beam.part_number == pn
    n = a + b - 1
    assert len(beam.interfaces) == n
    bend = np.array([(a - 1) * P, 0.0, 0.0])
    th = math.radians(angle)
    end = bend + (b - 1) * P * np.array([math.cos(th), math.sin(th), 0.0])
    assert anchor_xyz(beam, f"h{a - 1}") == pytest.approx(bend)
    assert anchor_xyz(beam, f"h{n - 1}") == pytest.approx(end)
    # consecutive holes stay one pitch apart round the bend
    pts = [anchor_xyz(beam, f"h{i}") for i in range(n)]
    assert [float(np.linalg.norm(q - p)) for p, q in zip(pts, pts[1:])] == pytest.approx([P] * (n - 1))
    axle_ends = angle < 89
    assert (beam.interface("h0").type.value == "TechnicAxleHole") is axle_ends


def test_bent_beam_53_degrees_is_the_3_4_5_triangle():
    assert math.degrees(math.atan2(4, 3)) == pytest.approx(53.13, abs=0.01)
    beam = TechnicBentBeam(4, 6, 53.13)  # 5-unit arm lands on the grid
    assert anchor_xyz(beam, "h8")[:2] == pytest.approx([(3 + 3) * P, 4 * P], abs=0.01)


def test_technic_brick_holes_between_studs():
    brick = TechnicBrick(8)
    assert brick.part_number == "3702"
    xs = [anchor_xyz(brick, f"h{i}")[0] for i in range(7)]
    assert xs == pytest.approx([-24, -16, -8, 0, 8, 16, 24])
    assert all(anchor_xyz(brick, f"h{i}")[2] == pytest.approx(TECHNIC.brick_hole_z) for i in range(7))
    lo, hi = extent(brick)
    assert hi[0] - lo[0] == pytest.approx(8 * P - 0.2)
    assert hi[1] - lo[1] == pytest.approx(TECHNIC.brick_width)
    assert hi[2] == pytest.approx(TECHNIC.brick_height + 1.7)  # studs on top
    assert brick.anchor("top").frame.position[2] == pytest.approx(TECHNIC.brick_height)


def test_frame_perimeter_holes_and_size():
    frame = TechnicFrame(5, 7)
    assert frame.part_number == "64179" and TechnicFrame(5, 11).part_number == "64178"
    assert len(frame.interfaces) == 2 * (5 + 7) - 4
    lo, hi = extent(frame)
    assert hi - lo == pytest.approx([6 * P + W, 4 * P + W, W])
    assert frame.hole_at(6, 4).anchor.frame.position == pytest.approx([48.0, 32.0, 0.0])
    with pytest.raises(KeyError):
        frame.hole_at(3, 2)  # open centre


def test_panel_envelope_box():
    env = TechnicPanelEnvelope(5, 3, 1)
    lo, hi = extent(env)
    assert hi - lo == pytest.approx([5 * P - 0.8, 3 * P - 0.8, P - 0.8])
    assert anchor_xyz(env, "m3") == pytest.approx([4 * P, 2 * P, 0.0])
    assert len(env.interfaces) == 4


@pytest.mark.parametrize("length,friction,pn", [(2, True, "2780"), (2, False, "3673"), (3, True, "6558"), (3, False, "32556")])
def test_pin_lengths_and_units(length, friction, pn):
    pin = TechnicPin(length, friction=friction)
    assert pin.part_number == pn
    lo, hi = extent(pin)
    assert lo[2] == pytest.approx(-TECHNIC.pin_half)
    assert hi[2] == pytest.approx(TECHNIC.pin_half + (P if length == 3 else 0))
    assert hi[0] == pytest.approx(TECHNIC.pin_collar_d / 2, abs=0.01)
    assert anchor_xyz(pin, "a")[2] == pytest.approx(4.0) and anchor_xyz(pin, "b")[2] == pytest.approx(-4.0)
    assert ("c" in [a.name.value for a in pin.anchors]) is (length == 3)
    with pytest.raises(ValueError):
        TechnicPin(4)


def test_other_pins_build():
    assert TechnicPinWithAxle().interface("a").type.value == "TechnicAxle"
    assert extent(TechnicHalfPin())[1][2] == pytest.approx(0.8 + 1.7)
    tb = TechnicTowballPin()
    assert extent(tb)[1][2] == pytest.approx(4.4 + 5.9 / 2, abs=0.01)


@pytest.mark.parametrize("n", range(2, 13))
def test_axle_length_and_units(n):
    axle = TechnicAxle(n)
    lo, hi = extent(axle)
    assert hi[2] - lo[2] == pytest.approx(n * P)
    assert hi[0] == pytest.approx(TECHNIC.axle_d / 2, abs=1e-3)
    assert [anchor_xyz(axle, f"u{i}")[2] for i in range(n)] == pytest.approx([4 + 8 * i for i in range(n)])
    assert axle.part_number is not None


def test_axle_with_stop():
    axle = TechnicAxle(3, stop=True)
    assert axle.part_number == "24316"
    assert extent(axle)[1][0] == pytest.approx(TECHNIC.pin_collar_d / 2, abs=0.01)
    assert TechnicAxle(7, stop=True).__checks__()[0]["code"] == "technic.non_production_length"


def test_bushes_and_axle_connector():
    assert extent(TechnicBush())[1][2] - extent(TechnicBush())[0][2] == pytest.approx(7.8)
    assert extent(TechnicHalfBush())[1][2] == pytest.approx(1.8)
    conn = TechnicAxleConnector()
    assert [anchor_xyz(conn, n)[2] for n in ("u0", "u1")] == pytest.approx([-4.0, 4.0])


@pytest.mark.parametrize("number,angle", [(1, None), (2, 180.0), (3, 157.5), (4, 135.0), (5, 112.5), (6, 90.0)])
def test_angle_connector_legs_on_the_grid(number, angle):
    conn = TechnicAngleConnector(number)
    assert anchor_xyz(conn, "leg0") == pytest.approx([P, 0.0, 0.0])
    if angle is None:
        assert len(conn.interfaces) == 2
    else:
        th = math.radians(angle)
        assert anchor_xyz(conn, "leg1") == pytest.approx([P * math.cos(th), P * math.sin(th), 0.0])
    with pytest.raises(ValueError):
        TechnicAngleConnector(7)


def _stack(friction):
    asm = Assembly()
    lower, upper, pin = TechnicBeam(5), TechnicBeam(3), TechnicPin(2, friction=friction)
    asm.ground(lower)
    asm.connect(lower.hole(2), pin.interface("b"))
    joint = asm.connect(pin.interface("a"), upper.hole(0), angle=0.5).joint if not friction else \
        asm.connect(pin.interface("a"), upper.hole(0)).joint
    return asm, lower, upper, joint


def test_pin_joins_beams_on_the_8mm_grid():
    asm, lower, upper, joint = _stack(friction=False)
    assert type(joint).__name__ == "RevoluteJoint"
    assert anchor_world(upper, "h0", asm) == pytest.approx([2 * P, 0.0, P])
    # frictionless: the upper beam turned 0.5 rad about the pin
    h2 = anchor_world(upper, "h2", asm)
    assert h2 == pytest.approx([2 * P + 2 * P * math.cos(0.5), 2 * P * math.sin(0.5), P])


def test_friction_pin_is_rigid():
    asm, lower, upper, joint = _stack(friction=True)
    assert type(joint).__name__ == "RigidJoint"
    assert anchor_world(upper, "h2", asm) == pytest.approx([4 * P, 0.0, P])


def test_axle_rules():
    asm = Assembly()
    beam, axle, bush = TechnicBeam(3), TechnicAxle(4), TechnicBush()
    asm.ground(beam)
    spin = asm.connect(beam.hole(1), axle.unit(0)).joint
    lock = asm.connect(axle.unit(2), bush.interface("c")).joint
    assert type(spin).__name__ == "RevoluteJoint" and type(lock).__name__ == "RigidJoint"
    assert anchor_world(bush, "c", asm) == pytest.approx([P, 0.0, 2 * P])
    thin = TechnicThinBeam(3)
    with pytest.raises(IncompatibleInterfaces):
        asm.connect(TechnicPin().interface("a"), thin.hole(0))  # pin in an axle hole


def test_brick_hole_takes_a_pin_across_the_width():
    asm = Assembly()
    brick, pin = TechnicBrick(4), TechnicPin(2)
    asm.ground(brick)
    asm.connect(brick.hole(1), pin.interface("b"))
    centre = anchor_world(pin, "a", asm) - anchor_world(pin, "b", asm)
    assert abs(centre[1]) == pytest.approx(P) and centre[0] == pytest.approx(0) and centre[2] == pytest.approx(0)


@pytest.mark.parametrize("bad", [3, 9, 18])
def test_technic_brick_rejects_odd_or_long(bad):
    with pytest.raises(ValueError, match="TechnicBrick"):
        TechnicBrick(bad)


# Volumes of the B-rep built by the replicad kernel (kernel-api render to
# STL, signed-tetrahedron sum), recorded when the parts were written.
KERNEL_VOLUMES = {"beam3": 673.940, "beam15": 3857.872}


@pytest.mark.parametrize("n,key", [(3, "beam3"), (15, "beam15")])
def test_beam_volume_matches_kernel(n, key):
    assert TechnicBeam(n).volume == pytest.approx(KERNEL_VOLUMES[key], rel=2e-3)

