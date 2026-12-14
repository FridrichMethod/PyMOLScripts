"""Reopen the rendered gallery with pymol -kcqy tests/check_demos.py."""

from math import isclose
from pathlib import Path

import numpy as np
from PIL import Image
from pymol import cmd


def check_image(path):
    with Image.open(path) as image:
        if image.format != "PNG" or image.size != (2400, 1800):
            raise ValueError(f"{path} must be a 4 by 3 inch PNG at 600 dpi")
        dpi = image.info.get("dpi", (0, 0))
        if not all(isclose(value, 600, abs_tol=0.02) for value in dpi):
            raise ValueError(f"{path} has unexpected resolution {dpi}")
        bounds = image.getchannel("A").getbbox()
        if not bounds or not (
            0 < bounds[0] and 0 < bounds[1] and bounds[2] < image.width and bounds[3] < image.height
        ):
            raise ValueError(f"{path} is empty or touches the image boundary")


def check_pair(name, first, second, detail, atom_count):
    for suffix in ("", "_detail"):
        check_image(Path("assets") / f"demo_{name}{suffix}.png")
    cmd.load(f"build/demos/{name}.pse")
    scenes = cmd.get_scene_list()
    if first not in scenes or second not in scenes:
        raise ValueError(f"{name} is missing a view in {scenes}")
    cameras = {}
    for scene in scenes:
        cmd.scene(scene, "recall", animate=0)
        cameras[scene] = cmd.get_view()
    cmd.scene(second, "recall", animate=0)
    if cmd.count_atoms(f"({detail}) and enabled", state=1) != atom_count:
        raise ValueError(f"{second} should show {atom_count} atoms of {detail}")
    print(f"Checked {name} and its {len(scenes)} scenes")
    return np.array([cameras[first], cameras[second]])


print("PyMOL", cmd.get_version()[0])
check_pair(
    "cartoon", "fold_overview", "sheet_detail", "central_sheet and rep cartoon and name CA", 31
)
check_pair("na", "nova_hairpin", "gc_pair_detail", "gc_pair and rep sticks", 43)
check_pair("sticks", "pocket_contacts", "ligand_density", "lipoyl_amp and rep sticks", 34)
enabled = cmd.get_names("objects", enabled_only=1)
if cmd.get_type("density") != "object:mesh" or "density" not in enabled:
    raise ValueError("The ligand density mesh is missing or hidden")

surface = check_pair("surface", "region_surface", "region_cutaway", "analog and rep spheres", 37)
potential = check_pair(
    "apbs", "potential_surface", "potential_cutaway", "analog and rep spheres", 37
)
if not np.allclose(surface, potential, atol=1e-4, rtol=0):
    raise ValueError("The two BirA panels must use matching cameras")
if (
    cmd.get_type("potential") != "object:map"
    or cmd.get_type("electrostatics") != "object:ramp"
    or cmd.get("surface_color", "chain_a") != "electrostatics"
):
    raise ValueError("Missing APBS map or surface coloring")
if not np.allclose(
    cmd.get_coords("chain_a and name CA"),
    cmd.get_coords("apbs_input and name CA"),
    atol=0.002,
    rtol=0,
):
    raise ValueError("The prepared APBS chain and deposited chain A are in different frames")
