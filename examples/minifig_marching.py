"""A minifigure marching: the left foot on the studs, the right leg lifted.

Same figure and brick as minifig_on_brick.py, second pose
(``MINIFIG_POSES["march"]``): the right leg swings 45 deg forward so its foot
clears the studs, the arms swing opposite (left forward, right back) and the
head turns. The figure is placed by its soles' plane under the hips, so the
planted left foot sits on the studs.

Run: python minifig_marching.py  (or Play in the CADbuildr Prototype)
"""

from cadbuildr.foundation import Assembly, show
from cadbuildr_projects.lego import MINIFIG_POSES, LegoBrick, Minifig, StudInterface

POSE = MINIFIG_POSES["march"]

scene = Assembly()
studs = StudInterface(scene)
brick = studs.ground(LegoBrick(4, 2, color="bright_green"))
studs.on_top_of(
    Minifig(**POSE, torso_color="bright_blue", legs_color="black"),
    of=brick,
    at=(0, 0.5),
)
show(scene)
