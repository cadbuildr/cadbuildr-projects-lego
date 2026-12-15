# Changelog

All notable changes to this project are documented in this file.

## Unreleased

- Synced with the monorepo package: `Minifig` (posable minifigure), stud
  interface placement, brick undersides, project entry points with parameter
  schemas, tests.
- Dependencies: `cadbuildr-foundation>=0.2.17,<0.5.0` (tested on 0.4.2) and
  `cadbuildr-stdlib>=0.6.0,<0.7.0`; build backend is hatchling.
- Demo site: runs on Foundation 0.4.2 in the browser, builds with relative
  URLs, and is published at
  <https://cadbuildr--cadbuildr-projects-lego.cadbuildr.io> from the
  `gh-pages` branch that `.github/workflows/site.yml` pushes.

## 0.1.0 - 2026-03-30

- Initial sync from the monorepo for `cadbuildr_projects/lego`.
- Added package metadata, source modules, examples, and lockfile.
- Added repository `.gitignore` for local/build/cache artifacts.
