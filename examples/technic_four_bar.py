"""Technic four-bar linkage: beams on frictionless pins, loop closed by connect()."""

from cadbuildr.foundation import show

from cadbuildr_projects.lego.technic import FourBarLinkage

linkage = FourBarLinkage(crank_angle=40.0)
print(linkage.check())  # [] -> every pin sits on the 8 mm grid and the loop closes
show(linkage)
