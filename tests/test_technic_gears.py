"""Technic gears: module 1 sizes, centre distances on the half-stud grid, the
mesh checks, tooth-in-gap phasing, and the two demos."""

import math

import numpy as np
import pytest
from cadbuildr.foundation import Assembly

from _technic_helpers import anchor_world, world
from cadbuildr_projects.lego.technic import (
    FourBarLinkage,
    TechnicAssembly,
    TechnicBevelGear,
    TechnicCrownGear,
    TechnicDoubleBevelGear,
    TechnicSpurGear,
    TechnicTurntable,
    TechnicWormGear,
    WormGearTrain,
    four_bar_positions,
    technic_gear_outline,
    grid_distance_ok,
    required_centre_distance,
)

P = 8.0


@pytest.mark.parametrize("z", [8, 12, 16, 20, 24, 36, 40])
def test_spur_gear_module_1_sizes(z):
    g = TechnicSpurGear(z)
    assert g.pitch_radius == pytest.approx(z / 2)
    body = g.operations[0]  # extents of large outlines are slow to estimate: read the DAG
    assert body.end.value - body.start.value == pytest.approx(3.6)
    coords = np.reshape(body.shape[0].coords, (-1, 2))
    assert np.hypot(coords[:, 0], coords[:, 1]).max() == pytest.approx(z / 2 + 1.0, abs=0.01)  # addendum 1 m
    pts = np.array(technic_gear_outline(z))
    r = np.hypot(pts[:, 0], pts[:, 1])
    assert r.min() == pytest.approx(z / 2 - 1.25, abs=1e-6)  # root circle: dedendum 1.25 m
    # involute outline area: teeth (thinned by backlash) fill a little less
    # than half the ring around the pitch circle -> between the circles of
    # radius r_p - 0.5 m and r_p
    area = 0.5 * abs(np.dot(pts[:, 0], np.roll(pts[:, 1], 1)) - np.dot(pts[:, 1], np.roll(pts[:, 0], 1)))
    assert math.pi * (z / 2 - 0.5) ** 2 < area < math.pi * (z / 2) ** 2
    assert g.interface("axis").type.value == "TechnicAxleHole"


def test_spur_part_numbers():
    assert {z: TechnicSpurGear(z).part_number for z in (8, 16, 24, 40)} == {8: "10928", 16: "94925", 24: "3648", 40: "3649"}
    assert TechnicSpurGear(12).part_number is None
    with pytest.raises(ValueError):
        TechnicSpurGear(7)


@pytest.mark.parametrize(
    "z1,z2,cd",
    [(8, 24, 16), (12, 20, 16), (24, 40, 32), (8, 40, 24), (16, 16, 16), (12, 36, 24), (20, 28, 24), (8, 16, 12)],
)
def test_centre_distances_on_the_grid(z1, z2, cd):
    assert required_centre_distance(TechnicSpurGear(z1), TechnicSpurGear(z2)) == pytest.approx(cd)
    assert grid_distance_ok(cd)


def test_grid_rule():
    assert grid_distance_ok(4 * math.sqrt(2))  # half-stud diagonal
    assert grid_distance_ok(20.0)  # 5 half studs (3-4-5 diagonal too)
    assert not grid_distance_ok(10.0)  # 8t + 12t
    assert not grid_distance_ok(14.0)  # 8t + 20t
    worm = TechnicWormGear()
    assert required_centre_distance(worm, TechnicSpurGear(24)) == pytest.approx(16.0)
    assert required_centre_distance(worm, TechnicSpurGear(8)) == pytest.approx(8.0)


def test_bevel_gears_taper_towards_the_apex():
    g = TechnicBevelGear(20)
    assert g.part_number == "32198"
    loft = g.operations[0]
    big, small = loft.shapes
    r_big = max(math.hypot(*big.coords[i:i + 2]) for i in range(0, len(big.coords), 2))
    r_small = max(math.hypot(*small.coords[i:i + 2]) for i in range(0, len(small.coords), 2))
    assert r_big == pytest.approx(11.0, abs=0.01)
    assert r_small / r_big == pytest.approx((10 - 3.6) / 10)  # scaled towards a 45 deg apex
    with pytest.raises(ValueError):
        TechnicBevelGear(16)


@pytest.mark.parametrize("z", [12, 20, 28, 36])
def test_double_bevel_full_size_at_mid_plane(z):
    g = TechnicDoubleBevelGear(z)
    low, mid, high = g.operations[0].shapes
    assert mid.coords == pytest.approx(list(np.ravel(technic_gear_outline(z))))
    assert low.coords == pytest.approx(high.coords)
    assert low.coords == pytest.approx(list(np.ravel(technic_gear_outline(z)) * (z / 2 - 1.8) / (z / 2)))


def test_crown_and_turntable():
    crown = TechnicCrownGear()
    teeth, rim_cut = crown.operations[:2]
    assert (teeth.start.value, teeth.end.value) == pytest.approx((-1.8, 1.8 + 2.0))
    assert rim_cut.cut.value and (rim_cut.start.value, rim_cut.end.value) == pytest.approx((1.8, 3.8))
    assert rim_cut.shape[0].radius.value < crown.root_radius
    tt = TechnicTurntable(angle=0.5)
    assert tt.top.teeth == 56 and tt.top.pitch_radius == pytest.approx(28.0)
    assert type(tt.turn).__name__ == "RevoluteJoint"


def test_worm_thread_is_module_1():
    w = TechnicWormGear()
    assert w.lead == pytest.approx(math.pi)
    core = w.operations[0]
    assert core.end.value - core.start.value == pytest.approx(15.6)
    assert core.shape[0].radius.value == pytest.approx(4.0 - 1.25)
    helix = [op for op in w.operations if type(op).__name__ == "Sweep"][0].path  # Thread -> helical sweep
    assert helix.pitch.value == pytest.approx(math.pi)
    assert helix.radius.value == pytest.approx(4.0 - 1.25)
    assert not helix.lefthand.value


def _ground_pair(z1, z2, distance, axial=0.0):
    asm = TechnicAssembly()
    a, b = TechnicSpurGear(z1), TechnicSpurGear(z2)
    asm.ground(a.anchor("axis"))
    asm.ground(b.anchor("axis"), at=(distance, 0.0, axial))
    asm.mesh(a, b)
    return asm


def _codes(asm):
    return sorted(i["code"] for i in asm.__checks__())


def test_mesh_check_on_grid_is_clean():
    assert _codes(_ground_pair(8, 24, 16.0)) == []


def test_mesh_check_warns_off_grid():
    assert _codes(_ground_pair(8, 12, 10.0)) == ["technic.off_grid_mesh"]


def test_mesh_check_wrong_distance_and_axial_offset():
    assert _codes(_ground_pair(8, 24, 17.0)) == ["technic.mesh_distance"]
    assert _codes(_ground_pair(8, 24, 16.0, axial=4.0)) == ["technic.mesh_axial"]


def test_mesh_check_axes_not_parallel():
    asm = TechnicAssembly()
    a, b = TechnicSpurGear(8), TechnicSpurGear(24)
    asm.ground(a.anchor("axis"))
    asm.ground(b.anchor("axis"), at=(16.0, 0.0, 0.0), z_axis=(1.0, 0.0, 0.0))
    asm.mesh(a, b)
    assert _codes(asm) == ["technic.mesh_axes"]


# --------------------------------------------------------------------------- #
# Demos
# --------------------------------------------------------------------------- #


def _inside(points, poly):
    """Even-odd ray cast for many points against one polygon (vectorised)."""
    x, y = points[:, 0:1], points[:, 1:2]
    xi, yi = poly[:, 0], poly[:, 1]
    xj, yj = np.roll(xi, 1), np.roll(yi, 1)
    cond = (yi > y) != (yj > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        xc = (xj - xi) * (y - yi) / (yj - yi) + xi
    return np.count_nonzero(cond & (x < xc), axis=1) % 2 == 1


def _gear_in_plane(gear, asm):
    t, q = world(gear, asm)
    w, z = q[0], q[3]  # rotation about Z only (axes along Z)
    angle = 2 * math.atan2(z, w)
    pts = np.array(technic_gear_outline(gear.teeth))
    c, s = math.cos(angle), math.sin(angle)
    return pts @ np.array([[c, s], [-s, c]]) + t[:2]


def test_worm_gear_train_meshes_on_the_grid_without_tooth_clash():
    train = WormGearTrain()
    issues = train.check()
    assert [i for i in issues if i["severity"] != "info"] == []
    assert len(train.gear_meshes) == 3 and len(train.relations) == 3
    assert train.ratio == pytest.approx(1 / 360)
    g8a, wheel, g24, g8b, g40 = train.gears
    axis = lambda g: anchor_world(g, "axis", train)  # noqa: E731
    assert np.linalg.norm((axis(g24) - axis(g8a))[:2]) == pytest.approx(16.0)
    assert np.linalg.norm((axis(g40) - axis(g8b))[:2]) == pytest.approx(24.0)
    worm_c = anchor_world(train.worm, "axis", train)
    assert worm_c == pytest.approx([-16.0, 0.0, 16.0])
    assert axis(wheel) == pytest.approx([0.0, 0.0, 16.0])
    for driver, driven in ((g8a, g24), (g8b, g40)):
        a, b = _gear_in_plane(driver, train), _gear_in_plane(driven, train)
        assert not _inside(a, b).any() and not _inside(b, a).any()


def test_gear_train_misphased_teeth_would_clash():
    # sanity check of the clash test: rotate the driven gear half a tooth
    train = WormGearTrain()
    g8a, _, g24, _, _ = train.gears
    a = _gear_in_plane(g8a, train)
    b = _gear_in_plane(g24, train) - [16.0, 0.0]
    c, s = math.cos(math.pi / 24), math.sin(math.pi / 24)
    b = b @ np.array([[c, s], [-s, c]]) + [16.0, 0.0]
    assert _inside(a, b).any() or _inside(b, a).any()


@pytest.mark.parametrize("deg", [0, 45, 90, 180, 270])
def test_four_bar_closes_for_every_crank_angle(deg):
    fb = FourBarLinkage(crank_angle=deg)
    issues = fb.check()
    assert [i for i in issues if i["severity"] == "error"] == []
    ground, crank, coupler, rocker = fb.links
    A, B = four_bar_positions(7, 2, 6, 4, math.radians(deg))
    assert anchor_world(crank, "h2", fb)[:2] == pytest.approx(A)
    assert anchor_world(rocker, "h4", fb)[:2] == pytest.approx(B, abs=1e-6)
    assert anchor_world(coupler, "h6", fb)[:2] == pytest.approx(B, abs=1e-6)
    zs = [anchor_world(link, "h0", fb)[2] for link in fb.links]
    assert zs == pytest.approx([0.0, 8.0, 16.0, 8.0])  # grid layers
    assert np.linalg.norm(B - [56.0, 0.0]) == pytest.approx(32.0)


def test_four_bar_crank_and_rocker_never_overlap():
    for deg in range(0, 360, 10):
        A, B = four_bar_positions(7, 2, 6, 4, math.radians(deg))
        # rocker body (D->B) stays clear of the crank's swept disc (r 16 + 3.6)
        d = np.array([56.0, 0.0])
        ts = np.linspace(0, 1, 21)[:, None]
        seg = d + ts * (B - d)
        assert np.linalg.norm(seg, axis=1).min() > 16 + 3.6 + 3.6


def test_four_bar_that_cannot_close_raises():
    with pytest.raises(ValueError, match="does not close"):
        four_bar_positions(7, 2, 2, 2, 0.0)


def test_plain_assembly_still_works_with_interfaces():
    asm = Assembly()
    asm.ground(TechnicSpurGear(8))
    assert asm.check() == []
