# cadbuildr_projects.lego

## Summary

LEGO-inspired primitives and assembly builders in the `cadbuildr_projects` namespace.

- `LegoBrick`: studs centred on the 8 mm grid; the underside clutches like
  the real thing (LUGNET dimensions [S46] in `constants.py`): hollow tubes
  OD 6.51 between every four studs on 2 x N bricks, 1.5 mm measured walls,
  no guessed 1 x N pins (their diameter is unknown; pass `pin_diameter`).
- `StudInterface` (stud-grid placement), `LegoRow`, `LegoFort`, `MatrixLegoArt`.
- `Minifig(left_arm, right_arm, left_leg, right_leg, head_turn, ...)`: a
  minifigure (hips, legs with anti-stud feet, trapezoid torso with a neck
  stud and shoulder pins, L-shaped arms, C-clip hands for a 3.2 mm bar on
  the wrist faces, head with a top stud), posed by revolute `connect`s
  (degrees, positive = forward / to the figure's left). Named poses:
  `Minifig(**MINIFIG_POSES["march"])` (`stand`, `wave`, `march`). Its
  `bottom` anchor stands it on bricks like any brick:
  `studs.on_top_of(Minifig(...), of=brick, at=(0, 0.5))`.

Examples: `examples/fort.py`, `examples/minifig_on_brick.py` (waving on a
2x4), `examples/minifig_marching.py` (second pose).

## Tags

cad, python, lego, assembly

## Status

yellow

## Guidelines

- Keep LEGO dimensions and stud spacing constants centralized, each with its
  source (print-at-home map, `docs/strategy/ecosystems/print-at-home.md`).
- Place bricks with `StudInterface` (foundation anchors + RigidJoints): relative `on_top_of`/`beside`, or absolute grid cells via `place(brick, at=(n_x, n_y, n_z))` with a `grid_origin` for centering. Never translate assemblies by hand.
- Keep examples deterministic enough for snapshot and DAG checks.
- Minifigure sizes live in `MINIFIG` (`minifig.py`), derived from the brick
  module where they touch the grid (2 studs wide, feet on the stud pitch);
  limbs are posed through `PivotPin` / `PivotHole` connects, never rotated
  by hand; hands ride on the arms' `wrist` faces. A pose keeps one sole on
  the soles' plane and none below it (a leg swung under ~36 deg forward or
  ~50 deg back dips into the brick); `tests/test_minifig.py` checks it.

## Dependencies

### Upstream

- cadbuildr-foundation

### Downstream

- (none)

## Demo site

Live at <https://cadbuildr--cadbuildr-projects-lego.cadbuildr.io>: the package
runs in the browser (Pyodide) and the CADbuildr kernel API meshes the result.
The source is in `github-io/`:

```bash
uv build --wheel
cd github-io
npm install
npm run dev
```

See `github-io/README.md` for how the site is built and published.
