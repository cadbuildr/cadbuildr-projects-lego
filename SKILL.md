---
name: cadbuildr-projects-lego
description: Build LEGO-style brick models and LEGO Technic-compatible mechanisms (beams, pins, axles, module 1 gears, frames) with cadbuildr_projects.lego; use when an agent must place Technic parts on the 8 mm grid, mesh gears, or build linkages.
---

# cadbuildr_projects.lego

Two layers:

* `cadbuildr_projects.lego`: `LegoBrick(n_length, n_width, short_height, color)`,
  `StudInterface(assembly)` (`ground`, `on_top_of`, `beside`, `place`),
  `LegoRow`, `LegoFort`, `MatrixLegoArt`.
* `cadbuildr_projects.lego.technic`: Technic parts, interfaces, gear meshes.

## Technic frames and anchors

* Beams: hole `h0` at the origin, beam along +X, holes along +Z, mid-plane
  z = 0. `beam.hole(i)` returns the interface (negative i counts from the end).
* Pins: collar at z = 0; interfaces `a` (z = +4), `b` (z = -4), 3L also `c`
  (z = +12). Put `b` in the lower beam and `a` in the upper one: beams end up
  8 mm apart.
* Axles: start at z = 0, unit interfaces `u0 .. u<n-1>` at z = 4 + 8 i
  (`axle.unit(i)`).
* Gears: axis +Z, mid-plane z = 0, tooth 0 on +X, interface `axis`
  (cross hole). Attributes `teeth`, `module` (1), `pitch_radius`, `face_width`.
* Worm: interfaces `u0` / `u1` (z = -4 / +4), `pitch_radius` 4.

## Connecting

```python
asm.ground(beam)                                   # first part
asm.connect(beam.hole(0), pin.interface("b"))      # child = the unplaced side
asm.connect(pin.interface("a"), crank.hole(0), angle=0.5)   # revolute DOF value (rad)
```

Rules: `TechnicPin` + `TechnicHole` -> revolute (frictionless) / rigid
(friction); `TechnicAxle` + `TechnicAxleHole` -> rigid (clock in 90 deg steps,
`clock=k`); `TechnicAxle` + `TechnicHole` -> revolute. A pin in an axle hole
raises `IncompatibleInterfaces`. Connecting two placed parts closes a loop and
is verified (0.001 mm): compute linkage angles first (`four_bar_positions`).
Parts with several interfaces of one type must be connected by interface,
not by part (else `AmbiguousConnect`).

## Gears

* Centre distance = `(z1 + z2) / 2` mm (worm: `4 + z / 2`):
  `required_centre_distance(a, b)`. Buildable when on the half-stud lattice
  `4 * sqrt(i^2 + j^2)` mm: `grid_distance_ok(d)`. 8+24, 12+20, 16+16 = 16 mm
  (2 holes); 8+40, 12+36, 20+28 = 24 mm; 24+40 = 32 mm; 8+12 = 10 mm is off-grid.
* Use `TechnicAssembly`: `asm.mesh(driver, driven, driver_joint, driven_joint)`
  records the mesh and adds a `GearRelation`; `asm.check()` then reports
  `technic.off_grid_mesh`, `technic.mesh_distance`, `technic.mesh_axes`,
  `technic.mesh_axial`.
* Phase meshing gears with the driven axle's revolute angle:
  `spur_mesh_angle(z1, z2, line_angle, driver_angle)` (gears are locked to
  the axle cross, so the axle angle sets the tooth phase).

## Demos

`FourBarLinkage(crank_angle=deg)` (ground 7, crank 2, coupler 6, rocker 4
units; layers z = 0 / 8 / 16) and `WormGearTrain(worm_angle=rad)` (1:360).

## Pitfalls

* Part classes `TechnicPin` / `TechnicAxle` (package top level) differ from
  the interface types of the same name in `technic.interfaces`.
* Bevel gears are lofts toward a 45 deg apex; there is no bevel mesh helper
  yet: place them by their `axis` anchors.
* Large gear outlines serialize in seconds (one sketch point per vertex).
