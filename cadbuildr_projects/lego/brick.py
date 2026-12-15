"""LEGO-like parametric brick."""

from __future__ import annotations

import random

from cadbuildr.foundation import (
    Circle,
    Extrusion,
    Part,
    Point,
    Rectangle,
    Sketch,
    make_anchor,
)

from .constants import DEFAULT_LEGO_PALETTE, LEGO_DIMENSIONS


class LegoBrick(Part):
    def __init__(
        self,
        n_length: int = 2,
        n_width: int = 2,
        short_height: bool = False,
        color: str | None = None,
    ):
        super().__init__()
        if n_length < 1 or n_width < 1:
            raise ValueError("LegoBrick dimensions must be >= 1 stud.")

        self.n_length = n_length
        self.n_width = n_width
        self.brick_length_mm = (
            n_length * LEGO_DIMENSIONS.stud_pitch - LEGO_DIMENSIONS.clearance
        )
        self.brick_width_mm = (
            n_width * LEGO_DIMENSIONS.stud_pitch - LEGO_DIMENSIONS.clearance
        )
        self.brick_height_mm = (
            LEGO_DIMENSIONS.plate_height
            if short_height
            else LEGO_DIMENSIONS.brick_height
        )

        self._build_outer_shell()
        self._build_inner_cavity()
        self._build_top_studs()
        self._build_inner_tubes()
        self._add_stud_anchors()

        if color is None:
            color = random.choice(DEFAULT_LEGO_PALETTE)
        self.paint(color)

    def _build_outer_shell(self) -> None:
        sketch = Sketch(self.xy())
        square = Rectangle.from_center_and_sides(
            sketch.origin, self.brick_length_mm, self.brick_width_mm
        )
        self.add_operation(Extrusion(square, self.brick_height_mm))

    def _build_inner_cavity(self) -> None:
        inner_length = self.brick_length_mm - 2 * LEGO_DIMENSIONS.wall_thickness
        inner_width = self.brick_width_mm - 2 * LEGO_DIMENSIONS.wall_thickness
        if inner_length <= 0.0 or inner_width <= 0.0:
            return
        sketch = Sketch(self.xy())
        cavity = Rectangle.from_center_and_sides(
            sketch.origin, inner_length, inner_width
        )
        cut_depth = self.brick_height_mm - (
            LEGO_DIMENSIONS.stud_height - LEGO_DIMENSIONS.clearance
        )
        self.add_operation(Extrusion(cavity, cut_depth, cut=True))

    def _build_top_studs(self) -> None:
        sketch = Sketch(self.xy())
        # stud centres on the 8 mm grid, symmetric about the brick centre (the
        # 0.1 mm side clearance must not shift them)
        x0 = -(self.n_length - 1) / 2.0 * LEGO_DIMENSIONS.stud_pitch
        y0 = -(self.n_width - 1) / 2.0 * LEGO_DIMENSIONS.stud_pitch
        self.stud_centers = [
            (x0 + i * LEGO_DIMENSIONS.stud_pitch, y0 + j * LEGO_DIMENSIONS.stud_pitch)
            for i in range(self.n_length)
            for j in range(self.n_width)
        ]
        for i in range(self.n_length):
            for j in range(self.n_width):
                center = Point(
                    sketch,
                    x0 + i * LEGO_DIMENSIONS.stud_pitch,
                    y0 + j * LEGO_DIMENSIONS.stud_pitch,
                )
                stud = Circle(center, LEGO_DIMENSIONS.stud_diameter / 2.0)
                self.add_operation(
                    Extrusion(
                        stud,
                        self.brick_height_mm,
                        self.brick_height_mm + LEGO_DIMENSIONS.stud_height,
                    )
                )

    def _add_stud_anchors(self) -> None:
        """Mating anchors at the brick center: `top` (stud side, +Z out),
        `bottom` (anti-stud side, mates onto studs), and `seat` (attachment
        frame at the base, +Z up — for grounding / side-by-side placement)."""
        self.add_anchor(make_anchor("top", (0.0, 0.0, self.brick_height_mm)))
        self.add_anchor(make_anchor("bottom", (0.0, 0.0, 0.0), z_down=True))
        self.add_anchor(make_anchor("seat", (0.0, 0.0, 0.0)))

    def _build_inner_tubes(self) -> None:
        """Underside that clutches studs (map §5, [S46]).

        2 x N and wider: hollow tubes at the centre of every four studs, OD
        6.51 (touches the four studs), from the floor to the cavity ceiling.
        1 x N: a solid pin between neighbouring studs when
        ``pin_diameter`` is known (it is not in the map, so by default the
        1 x N brick clutches on its walls only)."""
        d = LEGO_DIMENSIONS
        top = self.brick_height_mm - (d.stud_height - d.clearance)  # cavity ceiling
        if top <= 0.0:
            return
        sketch = Sketch(self.xy())
        x0 = -(self.n_length - 2) / 2.0 * d.stud_pitch  # first gap between studs
        y0 = -(self.n_width - 2) / 2.0 * d.stud_pitch
        self.tube_centers: list[tuple[float, float]] = []
        if self.n_length >= 2 and self.n_width >= 2:
            for i in range(self.n_length - 1):
                for j in range(self.n_width - 1):
                    x, y = x0 + i * d.stud_pitch, y0 + j * d.stud_pitch
                    ro, ri = d.tube_outer_diameter / 2.0, d.tube_inner_diameter / 2.0
                    self.add_operation(
                        Extrusion(Circle(Point(sketch, x, y), ro), top + 0.01)
                    )
                    self.add_operation(
                        Extrusion(Circle(Point(sketch, x, y), ri), top, cut=True)
                    )
                    self.tube_centers.append((x, y))
        elif d.pin_diameter is not None and max(self.n_length, self.n_width) >= 2:
            along_x = self.n_length >= self.n_width
            for k in range(max(self.n_length, self.n_width) - 1):
                x, y = (
                    (x0 + k * d.stud_pitch, 0.0)
                    if along_x
                    else (0.0, y0 + k * d.stud_pitch)
                )
                self.add_operation(
                    Extrusion(
                        Circle(Point(sketch, x, y), d.pin_diameter / 2.0), top + 0.01
                    )
                )
                self.tube_centers.append((x, y))
