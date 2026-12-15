"""Minifigure: stud-grid compatible, posed by revolute connects."""

import math

import pytest

from cadbuildr.foundation import Assembly
from cadbuildr.foundation.dag_utils import show_dag
from cadbuildr.foundation.math_utils import (
    quaternion_rotate_vector,
    tf_relative_to_frame,
)

from cadbuildr_projects.lego import (
    LEGO_DIMENSIONS,
    MINIFIG,
    MINIFIG_POSES,
    LegoBrick,
    Minifig,
    StudInterface,
)
from cadbuildr_projects.lego.minifig import SHOULDER_X, arm_profile

PITCH = LEGO_DIMENSIONS.stud_pitch


def _parts(fig, name):
    return [c for c in fig.components if c.name.value == name]


def _anchor_world(part, name, root):
    anchor = next(a for a in part.anchors if a.name.value == name)
    t, _ = tf_relative_to_frame(anchor.frame, root.frame)
    return t


def _to_world(part, point, root):
    t, q = tf_relative_to_frame(part.frame, root.frame)
    return [a + b for a, b in zip(t, quaternion_rotate_vector(q, point))]


def _side(fig, name, sign):
    return [
        p for p in _parts(fig, name) if math.copysign(1, p.frame.position[0]) == sign
    ][0]


POSES = [
    MINIFIG_POSES["wave"],
    MINIFIG_POSES["march"],
    dict(left_arm=-170, right_arm=75),
]


def _angle_deg(part):
    w = part.frame.quaternion[0]
    return math.degrees(2 * math.acos(max(-1.0, min(1.0, abs(w)))))


def test_feet_sit_on_the_stud_pitch():
    fig = Minifig()
    legs = _parts(fig, "minifig_leg")
    assert len(legs) == 2
    # each leg spans leg_w from its hip pin; centres land on +-pitch / 2
    centres = sorted(
        leg.frame.position[0] + math.copysign(MINIFIG.leg_w / 2, leg.frame.position[0])
        for leg in legs
    )
    assert centres == pytest.approx([-PITCH / 2, PITCH / 2])
    assert fig.height == pytest.approx(40.7)


def test_stands_on_a_2x4_brick_through_stud_interface():
    scene = Assembly()
    studs = StudInterface(scene)
    brick = studs.ground(LegoBrick(4, 2))
    fig = studs.on_top_of(Minifig(), of=brick, at=(0, 0.5))
    hips = _parts(fig, "minifig_hips")[0]
    t, _ = tf_relative_to_frame(hips.frame, scene.frame)
    # soles on the brick top, centred on one stud row
    assert t == pytest.approx(
        [0.0, PITCH / 2, LEGO_DIMENSIONS.brick_height + MINIFIG.leg_h]
    )


def test_pose_angles_reach_the_limbs():
    rest = Minifig()
    assert all(_angle_deg(p) == pytest.approx(0.0, abs=1e-3) for p in rest.components)
    posed = Minifig(left_arm=90, right_leg=30, head_turn=45)
    arms = _parts(posed, "minifig_arm")
    legs = _parts(posed, "minifig_leg")
    head = _parts(posed, "minifig_head")[0]
    assert sorted(round(_angle_deg(a)) for a in arms) == [0, 90]
    # hands ride on the arms: one hand turned with its arm
    hands = _parts(posed, "minifig_hand")
    assert sorted(round(_angle_deg(h)) for h in hands) == [0, 90]
    assert sorted(round(_angle_deg(l)) for l in legs) == [0, 30]
    assert _angle_deg(head) == pytest.approx(45)
    # positive leg swing moves the foot forward (-Y): the sole point goes to -Y
    right = [l for l in legs if l.frame.position[0] < 0][0]
    w, x = right.frame.quaternion[0], right.frame.quaternion[1]
    if w < 0:  # q and -q are the same rotation
        w, x = -w, -x
    theta = 2 * math.atan2(x, w)  # rotation about +X
    sole_y = MINIFIG.leg_h * math.sin(theta)  # the sole starts at (0, 0, -leg_h)
    assert sole_y == pytest.approx(-MINIFIG.leg_h / 2)


def test_builds_clean():
    dag = show_dag(Minifig(right_arm=150, head_turn=25))
    assert [c for c in dag.get("checks", []) if c["severity"] != "info"] == []


def _segments_cross(p1, p2, p3, p4):
    def orient(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    return (orient(p1, p2, p3) * orient(p1, p2, p4) < 0) and (
        orient(p3, p4, p1) * orient(p3, p4, p2) < 0
    )


def test_arm_profile_is_a_simple_polygon():
    # a self-crossing profile gives a degenerate solid (drawn as a bare outline)
    pts = arm_profile()
    edges = [(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]
    for i, e in enumerate(edges):
        for j, f in enumerate(edges):
            if abs(i - j) > 1 and {i, j} != {0, len(edges) - 1}:
                assert not _segments_cross(*e, *f), (e, f)


@pytest.mark.parametrize("pose", POSES)
def test_arms_pivot_on_the_shoulder_axis(pose):
    fig = Minifig(**pose)
    torso = _parts(fig, "minifig_torso")[0]
    for sign, tag in ((1, "l"), (-1, "r")):
        arm = _side(fig, "minifig_arm", sign)
        pin = _anchor_world(torso, f"shoulder_{tag}", fig)
        assert _anchor_world(arm, "shoulder", fig) == pytest.approx(pin)
        # the arm turns about X through the pin: its origin stays on the axis
        t, _ = tf_relative_to_frame(arm.frame, fig.frame)
        assert t == pytest.approx(pin)
        assert abs(pin[0]) == pytest.approx(SHOULDER_X)
        assert SHOULDER_X > MINIFIG.width / 2  # arm face clear of the torso


@pytest.mark.parametrize("pose", POSES)
def test_hands_sit_at_the_wrists(pose):
    fig = Minifig(**pose)
    for sign in (1, -1):
        arm = _side(fig, "minifig_arm", sign)
        hand = _side(fig, "minifig_hand", sign)
        wrist = _anchor_world(arm, "wrist", fig)
        assert _anchor_world(hand, "wrist", fig) == pytest.approx(wrist, abs=1e-6)
        t, _ = tf_relative_to_frame(hand.frame, fig.frame)
        assert t == pytest.approx(wrist, abs=1e-6)
        # the wrist is the forearm end, upper_arm + arm_w/2 below the shoulder
        # along the arm, forearm + arm_w/2 in front of it
        shoulder = _anchor_world(arm, "shoulder", fig)
        reach = math.dist(wrist[1:], shoulder[1:])
        a = MINIFIG.arm_w / 2
        assert reach == pytest.approx(
            math.hypot(MINIFIG.upper_arm + a, MINIFIG.forearm + a)
        )


@pytest.mark.parametrize("pose", POSES)
def test_legs_stay_coaxial_on_the_hip_axle(pose):
    fig = Minifig(**pose)
    origins = [
        tf_relative_to_frame(l.frame, fig.frame)[0] for l in _parts(fig, "minifig_leg")
    ]
    assert origins[0][1:] == pytest.approx(origins[1][1:])
    assert origins[0][1:] == pytest.approx([0.0, MINIFIG.leg_h])


def _sole_corners(leg, side):
    x1 = side * MINIFIG.leg_w
    ys = (MINIFIG.depth / 2, MINIFIG.depth / 2 - MINIFIG.foot_l)
    return [(x, y, -MINIFIG.leg_h) for x in (0.0, x1) for y in ys]


@pytest.mark.parametrize("name", ["stand", "wave", "march"])
def test_named_poses_keep_the_feet_on_or_above_the_studs(name):
    scene = Assembly()
    studs = StudInterface(scene)
    brick = studs.ground(LegoBrick(4, 2))
    fig = studs.on_top_of(Minifig(**MINIFIG_POSES[name]), of=brick, at=(0, 0.5))
    top = LEGO_DIMENSIONS.brick_height
    lowest = []
    for sign in (1, -1):
        leg = _side(fig, "minifig_leg", sign)
        zs = [_to_world(leg, p, scene)[2] for p in _sole_corners(leg, sign)]
        lowest.append(min(zs))
    assert min(lowest) == pytest.approx(top, abs=1e-6)  # one foot on the studs
    assert all(z >= top - 1e-6 for z in lowest)  # no foot dips into the brick
    if name == "march":
        assert max(lowest) > top + 0.5  # the stepping foot is lifted
