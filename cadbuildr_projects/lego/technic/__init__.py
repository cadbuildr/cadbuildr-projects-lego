"""LEGO Technic-compatible parts on the 8 mm grid: beams, pins, axles,
connectors, module 1 gears, frames, and their interfaces.

Items are named generically (``TechnicBeam(length=15)``); the matching
BrickLink part number, when there is one, is in ``part.part_number``.
Interface types (``TechnicHole``, ``TechnicPin``, ``TechnicAxleHole``,
``TechnicAxle``) live in :mod:`.interfaces` (the part classes ``TechnicPin``
and ``TechnicAxle`` exported here are the physical parts).
"""

from . import interfaces
from .beams import TechnicBeam, TechnicBentBeam, TechnicBrick, TechnicThinBeam
from .constants import TECHNIC, grid_distance_ok
from .demos import FourBarLinkage, WormGearTrain, four_bar_positions
from .frames import TechnicFrame, TechnicPanelEnvelope
from .gears import (
    TechnicBevelGear,
    TechnicCrownGear,
    TechnicDoubleBevelGear,
    TechnicSpurGear,
    TechnicTurntable,
    TechnicWormGear,
    technic_gear_outline,
)
from .mesh import TechnicAssembly, gear_mesh_issues, required_centre_distance, spur_mesh_angle
from .pins import (
    TechnicAngleConnector,
    TechnicAxle,
    TechnicAxleConnector,
    TechnicBush,
    TechnicHalfBush,
    TechnicHalfPin,
    TechnicPin,
    TechnicPinWithAxle,
    TechnicTowballPin,
)

__all__ = [
    "FourBarLinkage",
    "TECHNIC",
    "TechnicAngleConnector",
    "TechnicAssembly",
    "TechnicAxle",
    "TechnicAxleConnector",
    "TechnicBeam",
    "TechnicBentBeam",
    "TechnicBevelGear",
    "TechnicBrick",
    "TechnicBush",
    "TechnicCrownGear",
    "TechnicDoubleBevelGear",
    "TechnicFrame",
    "TechnicHalfBush",
    "TechnicHalfPin",
    "TechnicPanelEnvelope",
    "TechnicPin",
    "TechnicPinWithAxle",
    "TechnicSpurGear",
    "TechnicThinBeam",
    "TechnicTowballPin",
    "TechnicTurntable",
    "TechnicWormGear",
    "WormGearTrain",
    "four_bar_positions",
    "gear_mesh_issues",
    "grid_distance_ok",
    "interfaces",
    "required_centre_distance",
    "spur_mesh_angle",
    "technic_gear_outline",
]
