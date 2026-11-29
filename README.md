# cadbuildr_projects.lego

## Summary

LEGO-inspired primitives and assembly builders in the `cadbuildr_projects` namespace.

## Tags

cad, python, lego, assembly

## Status

yellow

## Guidelines

- Keep LEGO dimensions and stud spacing constants centralized.
- Place bricks with `StudInterface` (foundation anchors + RigidJoints): relative `on_top_of`/`beside`, or absolute grid cells via `place(brick, at=(n_x, n_y, n_z))` with a `grid_origin` for centering. Never translate assemblies by hand.
- Keep examples deterministic enough for snapshot and DAG checks.

## Dependencies

### Upstream

- cadbuildr-foundation

### Downstream

- (none)

## GitHub Pages demo (Vite + R3F)

Static browser demo for `kernel-api` + Pyodide lives next to this package:

`github-io/` — from that folder run `pnpm install` and `pnpm dev` after `uv build` in this repository root (see `github-io/README.md`: local wheel is served from `dist/`, foundation still from PyPI). Dependencies use published `@cadbuildr/cad-kernel-r3f` and `@cadbuildr/cad-pyodide-runtime` on npm (no local package links).
