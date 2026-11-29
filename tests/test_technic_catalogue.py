"""Every Technic library item and preset builds; the manifest lists them."""

import pytest
from cadbuildr.foundation.dag_utils import show_dag
from cadbuildr.foundation.library import get_manifest, items

import cadbuildr_projects.lego.technic  # noqa: F401  (registers the items)

ITEMS = items("cadbuildr_projects.lego.technic")
CASES = [(i.cls, name, dict(preset)) for i in ITEMS for name, preset in ({"default": {}} | i.presets).items()]


def test_catalogue_size():
    assert len(ITEMS) >= 20


@pytest.mark.parametrize("cls,name,preset", CASES, ids=[f"{c}-{n}" for c, n, _ in CASES])
def test_every_preset_builds_and_serializes(cls, name, preset):
    item = next(i for i in ITEMS if i.cls == cls)
    obj = item.obj(**preset)
    # Serializing large gear outlines takes seconds each (one sketch point
    # per vertex): serialize the small items here; test_large_items_serialize
    # covers one of each heavy kind.
    if not item.category.startswith(("LEGO Technic/Gears", "LEGO Technic/Demos")):
        dag = show_dag(obj)
        assert dag["rootNodeId"] in dag["DAG"]
    pn = getattr(obj, "part_number", "n/a")
    assert pn is None or isinstance(pn, str)


def test_manifest_lists_the_technic_items():
    manifest = get_manifest("cadbuildr_projects.lego.technic")
    names = {entry["name"] for entry in manifest["items"]}
    assert {"Technic beam (thick liftarm)", "Technic spur gear", "Technic worm gear train"} <= names


@pytest.mark.parametrize("make", ["spur8", "double_bevel12", "four_bar"])
def test_large_items_serialize(make):
    from cadbuildr_projects.lego.technic import FourBarLinkage, TechnicDoubleBevelGear, TechnicSpurGear

    obj = {"spur8": lambda: TechnicSpurGear(8), "double_bevel12": lambda: TechnicDoubleBevelGear(12),
           "four_bar": lambda: FourBarLinkage(30)}[make]()
    dag = show_dag(obj)
    assert dag["rootNodeId"] in dag["DAG"]
