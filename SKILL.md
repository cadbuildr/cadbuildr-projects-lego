---
name: cadbuildr-lego
description: "LEGO-inspired assembly helpers and examples for CADbuildr projects"
---

# Using `cadbuildr-projects-lego`

LEGO-inspired assembly helpers and examples for CADbuildr projects

## Guidelines

1. **Import & compose**: Import parametric parts, assemblies, and interfaces from `cadbuildr.lego` (or the package modules documented in `README.md`) rather than re-sketching standard geometry in downstream projects.
2. **Coordinate frames & anchors**: Mating anchors follow the CADbuildr Foundation convention (`+Z` outward normal from the mating face). Connect parts through typed `Interface` mates (`Assembly.connect` / `add_joint`) instead of hardcoded world offsets.
3. **Verification**: End runnable view scripts with `show(...)` at module scope and verify bounding envelopes and assembly clearances with `pytest`.
