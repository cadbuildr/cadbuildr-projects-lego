"""Dimensions and color palette for LEGO-like modeling.

Brick numbers are the print-at-home research map's LEGO rows
(``docs/strategy/ecosystems/print-at-home.md`` §5, §12.5), from the LUGNET
dimension FAQ and BrickLink help pages [S46]
(https://www.lugnet.com/~330/FAQ/Build/dimensions):

- pitch 8.0, brick 9.6, plate 3.2, stud Ø 4.8 x ~1.7 (1.6-1.8), 0.1 mm off
  every side of the outline (1 x 1 = 7.8) [S46].
- Wall 1.5 mm: the *measured* wall [S46]. The formula (8 - 4.8) / 2 gives
  1.6 and one blog comment says 1.2 [S47]. In a 7.8 mm wide 1 x N brick a
  1.5 wall leaves the 4.8 stud 0 mm of play (7.8 - 3.0 = 4.8, derived),
  1.6 a 0.2 mm interference, 1.2 a 0.6 mm gap. Test-print.
- Underside of 2 x N bricks: hollow tubes **between** four studs,
  OD = sqrt(2) x 8 - 4.8 = 6.51 (touches the four studs), wall 0.657 [S46].
- Underside of 1 x N bricks: a solid pin between studs; its diameter is
  unknown in the map (no citable figure, §12.5), so ``pin_diameter`` is
  ``None`` and 1 x N bricks get no pins unless you pass one.
"""

from dataclasses import dataclass
from math import sqrt


@dataclass(frozen=True)
class LegoDimensions:
    stud_pitch: float = 8.0
    brick_height: float = 9.6
    plate_height: float = 3.2
    wall_thickness: float = 1.5  # measured [S46]; formula 1.6, blog 1.2 [S47]
    stud_diameter: float = 4.8
    stud_height: float = 1.7
    tube_outer_diameter: float = sqrt(2.0) * 8.0 - 4.8  # 6.51, between 4 studs [S46]
    tube_wall: float = 0.657  # [S46]
    pin_diameter: float | None = None  # 1 x N underside pin: unknown in the map
    clearance: float = 0.2  # 0.1 per side [S46][S47]

    @property
    def tube_diameter(self) -> float:
        """Back-compat alias of :attr:`tube_outer_diameter`."""
        return self.tube_outer_diameter

    @property
    def tube_inner_diameter(self) -> float:
        """6.51 - 2 x 0.657 = 5.20 (derived)."""
        return self.tube_outer_diameter - 2.0 * self.tube_wall


LEGO_DIMENSIONS = LegoDimensions()

# Names map to colors registered in cadbuildr.foundation.constants.DEFAULT_COLORS.
LEGO_STORE_COLORS = {
    "bright_red": "bright_red",
    "bright_orange": "bright_orange",
    "bright_yellow": "bright_yellow",
    "bright_green": "bright_green",
    "bright_blue": "bright_blue",
    "medium_azure": "medium_azure",
    "lavender": "lavender",
    "coral": "coral",
    "white": "white",
    "black": "black",
    "tan": "tan",
    "light_bluish_gray": "light_bluish_gray",
    "dark_bluish_gray": "dark_bluish_gray",
    "reddish_brown": "reddish_brown",
}

# Standard LEGO-like palette with representative hex values.
LEGO_STANDARD_COLOR_HEX = {
    "bright_red": "#C91A09",
    "bright_orange": "#E76318",
    "bright_yellow": "#F2CD37",
    "bright_green": "#4B9F4A",
    "bright_blue": "#0055BF",
    "medium_azure": "#36AEBF",
    "lavender": "#A06EB9",
    "coral": "#FF6D77",
    "white": "#F4F4F4",
    "black": "#111111",
    "tan": "#DEC69C",
    "light_bluish_gray": "#A0A5A9",
    "dark_bluish_gray": "#6C6E68",
    "reddish_brown": "#582A12",
}

STANDARD_LEGO_COLORS = list(LEGO_STANDARD_COLOR_HEX.keys())

DEFAULT_LEGO_PALETTE = [
    LEGO_STORE_COLORS["bright_red"],
    LEGO_STORE_COLORS["bright_orange"],
    LEGO_STORE_COLORS["bright_yellow"],
    LEGO_STORE_COLORS["bright_green"],
    LEGO_STORE_COLORS["bright_blue"],
    LEGO_STORE_COLORS["medium_azure"],
    LEGO_STORE_COLORS["lavender"],
    LEGO_STORE_COLORS["white"],
]


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    token = hex_color.strip().lstrip("#")
    if len(token) != 6:
        raise ValueError(f"Invalid hex color '{hex_color}'. Expected #RRGGBB.")
    return int(token[0:2], 16), int(token[2:4], 16), int(token[4:6], 16)


def nearest_lego_color_from_hex(hex_color: str) -> str:
    """Map any hex color to the nearest standard LEGO color name."""
    target_r, target_g, target_b = _hex_to_rgb(hex_color)
    best_name = "bright_red"
    best_dist = float("inf")
    for name, palette_hex in LEGO_STANDARD_COLOR_HEX.items():
        r, g, b = _hex_to_rgb(palette_hex)
        dist = sqrt((target_r - r) ** 2 + (target_g - g) ** 2 + (target_b - b) ** 2)
        if dist < best_dist:
            best_dist = dist
            best_name = name
    return LEGO_STORE_COLORS[best_name]
