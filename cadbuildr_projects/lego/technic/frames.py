"""Technic open frames and panel envelopes."""

from __future__ import annotations

from typing import List, Tuple

from cadbuildr.foundation import CompactPolygon, Extrusion, Part, Sketch, make_anchor
from cadbuildr.foundation.library import Num, part

from ._geometry import cut_pin_holes
from .constants import FRAME_PARTS, TECHNIC
from .interfaces import TechnicHole

__all__ = ["TechnicFrame", "TechnicPanelEnvelope"]

P = TECHNIC.pitch


def _rounded_rect(sketch: Sketch, x0: float, y0: float, x1: float, y1: float, r: float) -> CompactPolygon:
    """Counter-clockwise rectangle with corner radius ``r`` (quarter arcs as bulges)."""
    b = 0.41421356237309503  # tan(90 deg / 4)
    coords = [
        x0 + r, y0, x1 - r, y0,
        x1, y0 + r, x1, y1 - r,
        x1 - r, y1, x0 + r, y1,
        x0, y1 - r, x0, y0 + r,
    ]
    return CompactPolygon(sketch, coords=coords, bulges=[0.0, b, 0.0, b, 0.0, b, 0.0, b])


@part(
    category="LEGO Technic/Frames",
    name="Technic open frame",
    standard="Technic system: 8 mm pitch, 7.2 mm members",
    configurations={"5 x 7": dict(width=5, length=7), "5 x 11": dict(width=5, length=11)},
)
class TechnicFrame(Part):
    """Open (studless) frame ``width`` x ``length`` holes: a 7.2 mm thick
    rectangular ring of 7.2 mm members through the outer row of holes, with a
    round pin hole (4.8, 6.2 x 0.8 counterbores) at every perimeter grid
    point. Frame: hole ``h0`` at the origin, the length along +X, the width
    along +Y, holes along +Z, mid-plane z = 0. Holes are named ``h<i>`` in
    perimeter order and also reachable by grid cell (:meth:`hole_at`).
    Part numbers 64179 (5 x 7), 64178 (5 x 11), BrickLink.

    Estimated: corner radius 3.6 mm, inner corners sharp. Not modelled: the
    side holes of the production frames.
    """

    def __init__(self, width: Num(min=3, max=15, step=1, integer=True, unit=None) = 5,
                 length: Num(min=3, max=15, step=1, integer=True, unit=None) = 7,
                 color: str = "light_bluish_gray"):
        super().__init__()
        w, n = int(width), int(length)
        if w != width or n != length or not 3 <= w <= 15 or not 3 <= n <= 15:
            raise ValueError(f"TechnicFrame: width and length must be integers 3..15, got {width!r} x {length!r}")
        self.width, self.length = w, n
        self.part_number = FRAME_PARTS.get((w, n)) or FRAME_PARTS.get((n, w))
        r, t = TECHNIC.beam_width / 2.0, TECHNIC.beam_width / 2.0
        X, Y = (n - 1) * P, (w - 1) * P
        self.add_operation(Extrusion(_rounded_rect(Sketch(self.xy()), -r, -r, X + r, Y + r, r), t, -t))
        inner = CompactPolygon(Sketch(self.xy()), coords=[r, r, X - r, r, X - r, Y - r, r, Y - r])
        self.add_operation(Extrusion(inner, t, -t, cut=True))
        cells: List[Tuple[int, int]] = [(i, 0) for i in range(n)]
        cells += [(n - 1, j) for j in range(1, w)]
        cells += [(i, w - 1) for i in range(n - 2, -1, -1)]
        cells += [(0, j) for j in range(w - 2, 0, -1)]
        self.cells = cells
        centres = [(i * P, j * P) for i, j in cells]
        cut_pin_holes(self, self.xy, centres, -t, t)
        for k, (x, y) in enumerate(centres):
            anchor = self.add_anchor(make_anchor(f"h{k}", (x, y, 0.0)))
            self.add_interface(TechnicHole(depth=2 * t), anchor, group="holes")
        self.paint(color)

    @property
    def size(self) -> Tuple[float, float, float]:
        b = TECHNIC.beam_width
        return ((self.length - 1) * P + b, (self.width - 1) * P + b, b)

    def hole_at(self, i: int, j: int):
        """Interface of the hole at grid cell (i along X, j along Y)."""
        try:
            return self.interface(f"h{self.cells.index((i, j))}")
        except ValueError:
            raise KeyError(f"TechnicFrame {self.width}x{self.length} has no hole at cell ({i}, {j})") from None


@part(
    category="LEGO Technic/Panels",
    name="Technic panel envelope",
    standard="Technic system: 8 mm grid keep-out",
    configurations={"3 x 5 x 1": dict(length=5, height=3, depth=1), "5 x 11 x 1": dict(length=11, height=5, depth=1)},
)
class TechnicPanelEnvelope(Part):
    """Keep-out envelope of a Technic panel / fairing: a box ``length`` x
    ``height`` x ``depth`` grid units (each 8 mm less 0.8 mm play), with
    ``TechnicHole`` mounting points ``m0`` .. ``m3`` at the four corner grid
    cells (+Z through the depth). Envelope only: panel surfaces are styled
    shells this package does not model.

    Frame: corner cell ``m0`` at the origin, length along +X, height +Y, depth
    centred on z = 0.
    """

    def __init__(self, length: Num(min=1, max=21, step=1, integer=True, unit=None) = 5,
                 height: Num(min=1, max=15, step=1, integer=True, unit=None) = 3,
                 depth: Num(min=1, max=7, step=1, integer=True, unit=None) = 1,
                 color: str = "medium_azure"):
        super().__init__()
        dims = [int(v) for v in (length, height, depth)]
        if [length, height, depth] != dims or min(dims) < 1:
            raise ValueError(f"TechnicPanelEnvelope: sizes must be positive integers, got {(length, height, depth)!r}")
        self.length, self.height, self.depth = dims
        play = P - TECHNIC.beam_width
        lx, ly, lz = (d * P - play for d in dims)
        x0, y0 = -P / 2 + play / 2, -P / 2 + play / 2
        box = CompactPolygon(Sketch(self.xy()), coords=[x0, y0, x0 + lx, y0, x0 + lx, y0 + ly, x0, y0 + ly])
        self.add_operation(Extrusion(box, lz / 2, -lz / 2))
        corners = {(0, 0), (self.length - 1, 0), (self.length - 1, self.height - 1), (0, self.height - 1)}
        for k, (i, j) in enumerate(sorted(corners)):
            anchor = self.add_anchor(make_anchor(f"m{k}", (i * P, j * P, 0.0)))
            self.add_interface(TechnicHole(depth=lz), anchor, group="mounts")
        self.size = (lx, ly, lz)
        self.paint(color)
