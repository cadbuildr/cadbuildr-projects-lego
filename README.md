# cadbuildr_projects.lego

## Summary

LEGO-inspired bricks and assembly builders (`StudInterface`, forts, pixel art)
and a LEGO Technic-compatible part library (`cadbuildr_projects.lego.technic`):
beams, pins, axles, connectors, module 1 involute gears, frames, with typed
interfaces that snap parts onto the 8 mm Technic grid.

Not affiliated with or endorsed by the LEGO Group. Items are named generically
(`TechnicBeam(length=15)`); compatible BrickLink part numbers are metadata
(`part.part_number`). No LEGO drawings, meshes or logos are used.

## Tags

cad, python, lego, technic, assembly, gears, mechanisms

## Status

yellow

## Guidelines

- Keep system dimensions centralized: `constants.py` (bricks) and
  `technic/constants.py` (Technic: 8.0 mm pitch, 7.2 mm beams, 4.8 mm holes,
  module 1 gears), each value cited or listed under `Estimated:`.
- Place parts with interfaces, never by hand: bricks with `StudInterface`,
  Technic parts with `assembly.connect(a.interface(...), b.interface(...))`.
- Record gear meshes with `TechnicAssembly.mesh()` so `check()` verifies the
  centre distances and warns on meshes off the half-stud grid.
- Checks go in `__checks__`; never override `check()`.
- Keep examples deterministic enough for snapshot and DAG checks.

## Dependencies

### Upstream

- cadbuildr-foundation (>=0.3.0,<0.4.0)
- cadbuildr-stdlib (>=0.5.0,<0.6.0): involute tooth outline

### Downstream

- (none)

## Quickstart

```bash
uv pip install -e . pytest
uv run --no-sync pytest -q
```

```python
from cadbuildr.foundation import Assembly
from cadbuildr_projects.lego.technic import TechnicBeam, TechnicPin

asm = Assembly()
lower, upper, pin = TechnicBeam(7), TechnicBeam(5), TechnicPin(2, friction=False)
asm.ground(lower)
asm.connect(lower.hole(3), pin.interface("b"))             # pin in hole 3
asm.connect(pin.interface("a"), upper.hole(0), angle=0.6)   # frictionless: revolute
print(asm.check())
```

Gears on axles, checked against the grid:

```python
from cadbuildr_projects.lego.technic import TechnicAssembly, TechnicAxle, TechnicBeam, TechnicSpurGear

asm = TechnicAssembly()
beam, a1, a2 = TechnicBeam(5), TechnicAxle(3), TechnicAxle(3)
g8, g24 = TechnicSpurGear(8), TechnicSpurGear(24)
asm.ground(beam)
j1 = asm.connect(beam.hole(0), a1.unit(0)).joint                       # axle turns in a round hole
j2 = asm.connect(beam.hole(2), a2.unit(0), angle=3.14159 / 24).joint   # tooth in gap
asm.connect(a1.unit(1), g8.interface("axis"))
asm.connect(a2.unit(1), g24.interface("axis"))
asm.mesh(g8, g24, j1, j2)   # 8t + 24t = 16 mm = 2 holes; adds a GearRelation
print(asm.check())          # no technic.* warnings
```

Demos: `examples/technic_four_bar.py`, `examples/technic_worm_gear_train.py`,
`examples/fort.py`.

## Technic catalogue

| Item | Options | Compatible part numbers (BrickLink) |
| --- | --- | --- |
| `TechnicBeam(length)` | 2-15 holes | 43857, 32523, 32316, 32524, 40490, 32525, 41239, 32278 |
| `TechnicThinBeam(length, end_holes)` | 2-15, axle / pin ends | 41677, 6632, 32449, 11478, 32063, 32065 |
| `TechnicBentBeam(arm_a, arm_b, angle)` | 3x5 / 2x4 L, 4-4, 6-4, 7-3 at 53.13 deg | 32526, 32140, 32348, 6629, 32271 |
| `TechnicBrick(length)` | 1 x 2..16 studs, N-1 holes | 3700, 3701, 3894, 3702, 2730, 3895, 32018, 3703 |
| `TechnicPin(length, friction)` | 2L / 3L, friction / frictionless | 2780, 3673, 6558, 32556 |
| `TechnicPinWithAxle(friction)`, `TechnicHalfPin`, `TechnicTowballPin` | | 43093, 3749, 4274, 6628 |
| `TechnicAxle(length, stop)` | 2-16 units, end stop | 32062, 4519, 3705, 32073, 3706, 44294, 3707, 60485, 3737, 23948, 3708; stop 24316, 87083, 15462, 55013 |
| `TechnicBush`, `TechnicHalfBush` | | 3713, 32123 |
| `TechnicAxleConnector`, `TechnicAngleConnector(number)` | #1-#6 (180 / 157.5 / 135 / 112.5 / 90 deg) | 59443; 32013, 32034, 32016, 32192, 32015, 32014 |
| `TechnicSpurGear(teeth)` | 8-60, module 1 involute | 10928 (8t), 94925 (16t), 3648 (24t), 3649 (40t) |
| `TechnicBevelGear(teeth)` | 12 / 20 | 6589, 32198 |
| `TechnicDoubleBevelGear(teeth)` | 12 / 20 / 28 / 36 | 32270, 32269, 46372, 32498 |
| `TechnicCrownGear`, `TechnicWormGear`, `TechnicTurntable` | 24t crown, single-start worm, 56t turntable | 3650, 4716, 48452 |
| `TechnicFrame(width, length)` | 5x7, 5x11 (any 3-15) | 64179, 64178 |
| `TechnicPanelEnvelope(length, height, depth)` | keep-out box + mounts | (envelope only) |
| `FourBarLinkage(crank_angle)`, `WormGearTrain(worm_angle)` | demos | |

Interfaces (`cadbuildr_projects.lego.technic.interfaces`): `TechnicHole`,
`TechnicPin`, `TechnicAxleHole`, `TechnicAxle`. Mate rules: pin in hole is
revolute (frictionless) or rigid (friction); axle in cross hole is rigid in
90 degree steps; axle in round hole is revolute; a pin does not fit an axle
hole.

## GitHub Pages demo (Vite + R3F)

Static browser demo for `kernel-api` + Pyodide lives next to this package:

`github-io/` — from that folder run `pnpm install` and `pnpm dev` after `uv build` in this repository root (see `github-io/README.md`: local wheel is served from `dist/`, foundation still from PyPI). Dependencies use published `@cadbuildr/cad-kernel-r3f` and `@cadbuildr/cad-pyodide-runtime` on npm (no local package links).
