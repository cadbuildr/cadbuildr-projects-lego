"""Shared helpers for the Technic tests (no kernel: geometry from the DAG)."""

import numpy as np
from cadbuildr.foundation.interference import estimate_part_extents
from cadbuildr.foundation.math_utils import tf_relative_to_frame


def extent(part):
    ext = estimate_part_extents(part)
    assert not ext.unknown, ext.unknown
    corners = np.vstack([b.corners() for b in ext.boxes])
    return corners.min(axis=0), corners.max(axis=0)


def anchor_xyz(part, name):
    return np.asarray(part.anchor(name).frame.position, dtype=float)


def world(component, assembly):
    t, q = tf_relative_to_frame(component.frame, assembly.frame)
    return np.asarray(t, dtype=float), q


def anchor_world(part, name, assembly):
    t, _ = tf_relative_to_frame(part.anchor(name).frame, assembly.frame)
    return np.asarray(t, dtype=float)
