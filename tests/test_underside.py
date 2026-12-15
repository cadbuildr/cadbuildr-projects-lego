"""Brick underside: tubes between studs (print-at-home map §8.3 #14-#15).

LUGNET dimension FAQ [S46]: tube OD = sqrt(2) x 8 - 4.8 = 6.51 at the centre
of every four studs; measured wall 1.5 (formula 1.6).
"""

import math

import pytest

from cadbuildr_projects.lego.brick import LegoBrick
from cadbuildr_projects.lego.constants import LEGO_DIMENSIONS as D


def test_dimensions_from_the_map():
    assert D.tube_outer_diameter == pytest.approx(6.51, abs=0.005)
    assert D.wall_thickness == 1.5
    assert D.tube_inner_diameter == pytest.approx(6.514 - 2 * 0.657, abs=0.01)
    assert D.pin_diameter is None  # unknown in the map: never guessed


@pytest.mark.parametrize("n, m, tubes", [(2, 2, 1), (4, 2, 3), (3, 3, 4), (6, 2, 5)])
def test_tubes_sit_between_four_studs(n, m, tubes):
    b = LegoBrick(n, m)
    assert len(b.tube_centers) == tubes
    studs = b.stud_centers
    for tx, ty in b.tube_centers:
        near = sorted(math.dist((tx, ty), s) for s in studs)[:4]
        assert near == pytest.approx([D.stud_pitch * math.sqrt(2) / 2] * 4)
        # the tube touches all four neighbouring studs
        assert near[0] - D.stud_diameter / 2 == pytest.approx(D.tube_outer_diameter / 2)
        assert (tx, ty) not in studs  # never under a stud (the old bug)


def test_studs_are_centred_and_1xn_has_no_guessed_pins():
    b = LegoBrick(1, 4)
    assert b.tube_centers == []
    ys = sorted(y for _, y in b.stud_centers)
    assert ys == pytest.approx([-12.0, -4.0, 4.0, 12.0])  # symmetric, 8 mm pitch
    assert LegoBrick(2, 2).stud_centers == [
        (-4.0, -4.0),
        (-4.0, 4.0),
        (4.0, -4.0),
        (4.0, 4.0),
    ]


def test_stud_fits_the_1xn_wall():
    inner = 1 * D.stud_pitch - D.clearance - 2 * D.wall_thickness
    assert inner == pytest.approx(
        D.stud_diameter
    )  # 7.8 - 3.0 = 4.8: zero play (derived)
