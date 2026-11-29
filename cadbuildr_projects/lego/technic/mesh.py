"""Gear meshing on the Technic grid: centre distances, phases, couplings and
the ``__checks__`` that report meshes off the grid.

Technic gears are module 1: two spur gears mesh at ``(z1 + z2) / 2`` mm; a
worm (pitch radius 4 mm) meshes a gear at ``4 + z / 2`` mm. Axles sit in
holes on the 8 mm grid, so a mesh is buildable when that distance is on the
half-stud lattice, ``4 * sqrt(i^2 + j^2)`` mm (8t + 24t = 16 mm, 12t + 20t =
16 mm, 8t + 16t = 12 mm via half-stud offsets; 8t + 12t = 10 mm is not).

``TechnicAssembly.mesh(driver, driven, driver_joint, driven_joint)`` records
a mesh (and couples the two axle joints with a ``GearRelation`` when given);
``TechnicAssembly.__checks__`` measures every recorded mesh in the placed
assembly and reports:

* ``technic.off_grid_mesh`` (warning) -- the required centre distance is not
  on the half-stud lattice;
* ``technic.mesh_distance`` (warning) -- the placed gears are not at the
  required distance;
* ``technic.mesh_axes`` (error) -- spur axes not parallel / worm axes not
  perpendicular;
* ``technic.mesh_axial`` (warning) -- the faces do not overlap along the axis.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

import numpy as np
from cadbuildr.foundation import Assembly, BoolParameter, FloatParameter, GearRelation
from cadbuildr.foundation.checks import issue
from cadbuildr.foundation.math_utils import quaternion_rotate_vector, tf_relative_to_frame

from .constants import grid_distance_ok

__all__ = [
    "TechnicAssembly",
    "gear_axis",
    "gear_mesh_issues",
    "required_centre_distance",
    "spur_mesh_angle",
]

_MESHES = "_technic_gear_meshes"
TOL = 0.05  # mm


def required_centre_distance(a: Any, b: Any) -> float:
    """Operating centre distance (mm) of two Technic gears (spur / worm)."""
    if not math.isclose(float(a.module), float(b.module)):
        raise ValueError(f"gears must share a module to mesh ({a.module} vs {b.module})")
    return float(a.pitch_radius) + float(b.pitch_radius)


def spur_mesh_angle(driver_teeth: int, driven_teeth: int, line_angle: float = 0.0,
                    driver_angle: float = 0.0) -> float:
    """Absolute angle (rad, about the common axis direction) of the driven
    gear that puts a gap of it on the driver tooth at the contact, with the
    line of centres at ``line_angle`` and the driver turned by
    ``driver_angle`` (both gears have tooth 0 on their +X)."""
    z1, z2 = int(driver_teeth), int(driven_teeth)
    base = 0.0 if z2 % 2 else math.pi / z2
    return line_angle + base + (line_angle - driver_angle) * z1 / z2


def gear_axis(gear: Any, frame: Any) -> tuple:
    """(centre, unit axis) of ``gear``'s ``axis`` anchor in ``frame`` (an
    assembly's frame)."""
    t, q = tf_relative_to_frame(gear.anchor("axis").frame, frame)
    axis = np.asarray(quaternion_rotate_vector(q, [0.0, 0.0, 1.0]), dtype=float)
    return np.asarray(t, dtype=float), axis / np.linalg.norm(axis)


def _name(c: Any) -> str:
    return getattr(getattr(c, "name", None), "value", None) or type(c).__name__


def gear_mesh_issues(assembly: Any) -> List[Dict[str, Any]]:
    """Check every mesh recorded on ``assembly`` (see the module docstring)."""
    out: List[Dict[str, Any]] = []
    for m in assembly.__dict__.get(_MESHES) or []:
        a, b, kind = m["driver"], m["driven"], m["kind"]
        names = [_name(a), _name(b)]
        label = f"{type(a).__name__}({a.teeth}) / {type(b).__name__}({b.teeth})"
        req = required_centre_distance(a, b)
        if not grid_distance_ok(req):
            out.append(issue(
                "warning", "technic.off_grid_mesh",
                f"{label}: centre distance {req:g} mm is not on the Technic half-stud grid "
                "(4 * sqrt(i^2 + j^2) mm).",
                names, fix="pick tooth counts whose (z1 + z2) / 2 is a multiple of 4 mm "
                "or a grid diagonal (e.g. 8 + 24, 12 + 20, 24 + 40)",
            ))
        ca, ua = gear_axis(a, assembly.frame)
        cb, ub = gear_axis(b, assembly.frame)
        d = cb - ca
        cross = np.cross(ua, ub)
        if kind == "worm":
            if abs(float(np.dot(ua, ub))) > 1e-3:
                out.append(issue("error", "technic.mesh_axes", f"{label}: worm and gear axes are not perpendicular.", names))
                continue
            dist = abs(float(np.dot(d, cross / np.linalg.norm(cross))))
            # The gear mid-plane must contain the worm axis, the worm centre must face the gear.
            worm, wheel = (a, b) if getattr(a, "KIND", "") == "worm" else (b, a)
            cw, uw = (ca, ua) if worm is a else (cb, ub)
            cg, ug = (cb, ub) if worm is a else (ca, ua)
            axial = abs(float(np.dot(cw - cg, ug)))
            along = abs(float(np.dot(cg - cw, uw)))
            limit_axial = wheel.face_width / 2.0
            limit_along = worm.face_width / 2.0
        else:
            if float(np.linalg.norm(cross)) > 1e-3:
                out.append(issue("error", "technic.mesh_axes", f"{label}: gear axes are not parallel.", names))
                continue
            axial = abs(float(np.dot(d, ua)))
            dist = float(np.linalg.norm(d - np.dot(d, ua) * ua))
            limit_axial = (a.face_width + b.face_width) / 2.0
            along, limit_along = 0.0, 1.0
        if abs(dist - req) > TOL:
            out.append(issue(
                "warning", "technic.mesh_distance",
                f"{label}: placed {dist:.3f} mm apart, mesh needs {req:g} mm.",
                names, delta={"mm": dist - req},
            ))
        if axial >= limit_axial - 1e-9 or along >= limit_along - 1e-9:
            out.append(issue(
                "warning", "technic.mesh_axial",
                f"{label}: the gears do not overlap along their axis ({axial:.2f} mm off).",
                names,
            ))
    return out


class TechnicAssembly(Assembly):
    """Assembly with Technic gear-mesh bookkeeping and checks."""

    def mesh(self, driver: Any, driven: Any, driver_joint: Any = None,
             driven_joint: Any = None, kind: Optional[str] = None,
             reverse: Optional[bool] = None) -> Dict[str, Any]:
        """Record that ``driver`` meshes ``driven`` (checked by ``__checks__``).

        With both axle joints (``RevoluteJoint``\\ s that turn the gears'
        axles) a ``GearRelation`` couples them: turning the driver by ``a``
        turns the driven gear by ``-a * z1 / z2`` (spur) or ``a / z2``
        (worm), from their current angles. ``reverse`` overrides the sense
        (default: reversed for spur pairs, not for a worm, whose sense depends
        on how the worm axle is oriented).
        """
        required_centre_distance(driver, driven)  # raises on a module mismatch
        if kind is None:
            kind = "worm" if "worm" in (getattr(driver, "KIND", ""), getattr(driven, "KIND", "")) else "spur"
        if kind not in ("spur", "worm"):
            raise ValueError(f"mesh: kind must be 'spur' or 'worm', got {kind!r}")
        record = {"driver": driver, "driven": driven, "kind": kind, "relation": None}
        if driver_joint is not None and driven_joint is not None:
            ratio = int(driver.teeth) / int(driven.teeth)
            if reverse is None:
                reverse = kind == "spur"
            a_in = float(driver_joint.angle.value)
            a_out = float(driven_joint.angle.value)
            offset = a_out + ratio * a_in if reverse else a_out - ratio * a_in
            relation = GearRelation(
                driver=driver_joint, driven=driven_joint,
                ratio=FloatParameter(value=ratio), reverse=BoolParameter(value=reverse),
                offset=FloatParameter(value=offset),
            )
            self.add_relation(relation)
            record["relation"] = relation
        meshes = self.__dict__.get(_MESHES)
        if meshes is None:
            meshes = []
            object.__setattr__(self, _MESHES, meshes)
        meshes.append(record)
        return record

    @property
    def gear_meshes(self) -> List[Dict[str, Any]]:
        return list(self.__dict__.get(_MESHES) or [])

    def __checks__(self):
        return gear_mesh_issues(self)
