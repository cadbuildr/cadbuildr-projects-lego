"""Technic interface types and their mate rules.

Each mating site is an anchor with +Z along the hole / pin / axle axis:

* ``TechnicHole`` (female): a round pin hole, anchor at the beam mid-plane.
* ``TechnicPin(friction)`` (male): one half of a pin, anchor at the centre of
  that half (4.0 mm from the pin centre), so a pin joins two beams one 8 mm
  grid unit apart.
* ``TechnicAxleHole`` (female): a cross-shaped hole (4-fold symmetric).
* ``TechnicAxle`` (male): one 8 mm unit of an axle, anchor at its centre.

Rules (``assembly.connect(a, b)``):

* ``TechnicPin`` <-> ``TechnicHole``: revolute for a frictionless pin, rigid
  for a friction pin (friction ridges hold the angle);
* ``TechnicAxle`` <-> ``TechnicAxleHole``: rigid, clocked in 90 degree steps;
* ``TechnicAxle`` <-> ``TechnicHole``: revolute (an axle spins in a round hole).

A pin in an axle hole has no rule, so ``connect`` raises
``IncompatibleInterfaces``.
"""

from __future__ import annotations

from cadbuildr.foundation.interfaces import Interface, Mate, mate_rule

__all__ = ["TechnicAxle", "TechnicAxleHole", "TechnicHole", "TechnicPin"]


class TechnicHole(Interface):
    """Round Technic pin hole (+Z along the hole, anchor at mid-thickness)."""

    PARAMS = ("depth",)
    ROLE = "female"
    AXISYMMETRIC = True
    REVERSIBLE = True


class TechnicPin(Interface):
    """One half of a Technic pin (+Z along the pin, anchor at the half's centre)."""

    PARAMS = ("friction",)
    ROLE = "male"
    AXISYMMETRIC = True


class TechnicAxleHole(Interface):
    """Cross-shaped Technic axle hole (+Z along the hole, mid-thickness)."""

    PARAMS = ("depth",)
    ROLE = "female"
    REVERSIBLE = True
    CLOCK_SYMMETRY = 4


class TechnicAxle(Interface):
    """One 8 mm unit of a Technic axle (+Z along the axle, unit centre)."""

    PARAMS = ()
    ROLE = "male"
    CLOCK_SYMMETRY = 4


@mate_rule(TechnicPin, TechnicHole, joint="revolute", flip=False)
def pin_in_hole(pin, hole, ctx):
    """A pin half in a round hole: turns freely, unless it has friction ridges."""
    if pin.params.get("friction"):
        return Mate(joint="rigid")
    return None


@mate_rule(TechnicAxle, TechnicAxleHole, flip=False)
def axle_in_axle_hole(axle, hole, ctx):
    """An axle through a cross hole: locked, in 90 degree steps."""
    return None


@mate_rule(TechnicAxle, TechnicHole, joint="revolute", flip=False)
def axle_in_round_hole(axle, hole, ctx):
    """An axle through a round pin hole: spins about its axis."""
    return None
