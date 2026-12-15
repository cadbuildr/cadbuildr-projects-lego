from cadbuildr.foundation import show
from cadbuildr_projects.lego import LegoFort

show(LegoFort(
    n_length_studs=24,
    n_width_studs=24,
    n_layers=4,
    colors=["white", "bright_orange"],
))
