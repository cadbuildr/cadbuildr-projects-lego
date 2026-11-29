# Changelog

All notable changes to this project are documented in this file.

## 0.2.0 - 2026-11-29

### Added
- `cadbuildr_projects.lego.technic`: LEGO Technic-compatible parts on the
  8 mm grid, named generically with BrickLink part numbers as metadata:
  thick / thin / bent beams, studded Technic bricks, 2L / 3L pins (friction
  and frictionless), pins with axle, half pins, towball pins, axles 2-12 (with
  stop variants), bushes, half bushes, axle connectors and connectors #1-#6,
  module 1 involute spur gears (8-40t), bevel 12 / 20, double-bevel
  12 / 20 / 28 / 36, 24t crown gear, worm, large turntable, open frames 5x7 /
  5x11 and panel envelopes.
- Interfaces `TechnicHole`, `TechnicPin`, `TechnicAxleHole`, `TechnicAxle`
  with mate rules (revolute for frictionless pins and axles in round holes,
  rigid for friction pins and axles in cross holes).
- `TechnicAssembly.mesh()` + `__checks__`: gear centre distances, warnings
  for meshes off the half-stud grid; `GearRelation` coupling.
- Demos: `FourBarLinkage` (crank-rocker) and `WormGearTrain` (1:360).
- Library entry point `lego_technic`, `@part` / `@assembly` presets.

### Changed
- Synced with the monorepo (Nov-27 refactor: joint-based `StudInterface`,
  `@cadbuildr_project` entry points, tests); requires
  `cadbuildr-foundation>=0.3.0,<0.4.0` and `cadbuildr-stdlib>=0.5.0,<0.6.0`;
  hatchling build; CI on Python 3.11 / 3.12.

## 0.1.0 - 2026-03-30

- Initial sync from the monorepo for `cadbuildr_projects/lego`.
- Added package metadata, source modules, examples, and lockfile.
- Added repository `.gitignore` for local/build/cache artifacts.
