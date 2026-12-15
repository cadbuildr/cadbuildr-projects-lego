"""A minifigure standing on a 2x4 brick, waving.

The figure's ``bottom`` anchor (soles, anti-stud side) clips onto the
brick's studs through StudInterface, like any brick: ``at=(0, 0.5)`` puts
its two feet on the middle stud pair of one row. Change POSE to re-pose
it (deg, e.g. ``dict(left_arm=30, right_arm=90)``): arms and legs swing
forward for positive angles, the head turns to the figure's left.

Run: python minifig_on_brick.py  (or Play in the CADbuildr Prototype)
"""

from cadbuildr.foundation import Assembly, show
from cadbuildr_projects.lego import MINIFIG_POSES, LegoBrick, Minifig, StudInterface

POSE = MINIFIG_POSES["wave"]  # right arm raised 120 deg, head turned 25 deg

scene = Assembly()
studs = StudInterface(scene)
brick = studs.ground(LegoBrick(4, 2, color="bright_green"))
studs.on_top_of(Minifig(**POSE), of=brick, at=(0, 0.5))
show(scene)
