"""Rebuild the new museum, its reusable glTF and the lighter browser version."""

from meshlib import *
from materials import palette
from halls import front_hall, rear_hall
from gardenwall import gate, boundary
from source import source
from furnishings import logistics, service
from paving import paving
from reliefs import exhibits
from reading_table import reading_group


def combined(light=False, with_plants=True, with_interiors=True):
    s = Scene("四川大学江姐纪念馆 · 庭院与常设展")
    palette(s)
    pcs, mats = source(2)
    paving(s, light)
    gate(s, pcs, mats, light)
    front_hall(s, light)
    rear_hall(s, light)
    service(s, light)
    side_roof = [
        a[0]
        for (g, name, _), parts in s.objects.items()
        if g.endswith("/侧厢房屋架") and name == "正脊"
        for a in parts
    ]
    assert side_roof and abs(np.concatenate(side_roof)[:, 0].mean() - 18.01) < 0.05, (
        "Check side wing roof alignment"
    )
    boundary(s, light)
    logistics(s, light)
    exhibits(s, pcs, mats, light)
    reading_group(s, pcs, mats, light)
    if with_interiors:
        from interior import interiors

        interiors(s, light)
    if with_plants:
        from planting import gardens, prune

        gardens(s, light)
        prune(s)
    return s


if __name__ == "__main__":
    import argparse

    a = argparse.ArgumentParser()
    a.add_argument("--web", action="store_true")
    a.add_argument("--no-ao", action="store_true")
    a.add_argument("--no-plants", action="store_true")
    a.add_argument("--no-interiors", action="store_true")
    a.add_argument("-o", "--output")
    args = a.parse_args()
    s = combined(args.web, not args.no_plants, not args.no_interiors)
    if args.web and not args.no_ao:
        from occlusion import bake

        bake(s)
    file = args.output or OUTPUT / ("jiangjie-light.glb" if args.web else "jiangjie.glb")
    s.save(file, compact="web" if args.web else False)
