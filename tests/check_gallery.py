"""Check gallery PNGs and reopen each PyMOL session under the repository settings."""

import json
from math import dist, isclose
from pathlib import Path

import numpy as np
from PIL import Image
from pymol import cmd

# Count atoms in enabled representations after recall. A named selection alone
# can survive a broken scene in which the feature is hidden.
VISIBLE_ATOMS = {
    "kras-raf/interface": {
        "patch and rep surface": 130,
        "gnp_site and rep sticks": 32,
        "(magnesium or zinc_sites) and rep spheres": 3,
    },
    "kras-raf/strands": {
        "patch and rep surface": 0,
        "(seam_a or seam_b) and name CA and rep cartoon": 15,
    },
    "kras-raf/contacts": {"atoms_in_front and rep sticks": 39},
    "zinc-fingers/complex": {"zn3 and rep spheres": 3, "helixdna and name C1' and rep cartoon": 22},
    "zinc-fingers/coordination": {"zn202 and rep nb_spheres": 1, "zinc_donors and rep sticks": 4},
    "bira/regions": {"chain_a and name CA and rep surface": 318},
    "bira/potential": {"chain_a and name CA and rep surface": 318},
    "bira/cutaway": {
        "analog and rep spheres": 37,
        "(n_shell or c_shell) and name CA and rep surface": 109,
        "middle and not foreground and name CA and rep cartoon": 186,
        "foreground and (rep cartoon or rep surface)": 0,
    },
    "bira/pocket": {
        "analog and rep spheres": 37,
        "(n_region or c_region) and name CA and rep cartoon": 109,
        "middle and name CA and rep surface": 186,
        "foreground and (rep cartoon or rep surface)": 0,
    },
    "nucleosome/core": {
        "dna_surface and name C1' and rep surface": 294,
        "histones and name CA and rep cartoon": 782,
        "tails and rep cartoon": 0,
    },
    "nucleosome/duplex": {
        "wrapped and name C1' and rep cartoon": 294,
        "tails and name CA and rep cartoon": 192,
        "dna_surface and rep surface": 0,
    },
    "nova-rna/hairpin": {"hairpin and rep cartoon": 419, "kh3 and rep cartoon": 663},
    "nova-rna/recognition": {
        "inner_bases and rep sticks": 42,
        "arg54 and name NH1+NH2 and rep sticks": 2,
        "ile41 and name N+O and rep sticks": 2,
    },
    "nova-rna/pair": {"gc_pair and rep sticks": 43},
    "lpla/pocket": {"lipoyl_amp and rep sticks": 34, "pocket_wall and name CA and rep cartoon": 63},
    "lpla/contacts": {"lipoyl_amp and rep sticks": 34, "side_chains and rep sticks": 14},
    "lpla/density": {"lipoyl_amp and rep sticks": 34, "side_chains and rep sticks": 0},
    "psph/fold": {"fold and name CA and rep cartoon": 221, "phosphoserine and rep spheres": 11},
    "psph/sheet": {
        "central_sheet and name CA and rep cartoon": 31,
        "fold and not central_sheet and rep cartoon": 0,
        "phosphoserine and rep sticks": 11,
    },
}

VISIBLE_OBJECTS = {
    "kras-raf/contacts": ("span", "object:measurement"),
    "zinc-fingers/coordination": ("metal_links", "object:measurement"),
    "nova-rna/recognition": ("recognition_links", "object:measurement"),
    "nova-rna/pair": ("base_links", "object:measurement"),
    "lpla/contacts": ("contact_lines", "object:measurement"),
    "lpla/density": ("density", "object:mesh"),
}

# Author chain/residue/atom and heavy-atom distances in angstroms, rounded
# as in the guides. The three G3-C18 pairs are from 1EC6 hydrog19-21.
CONTACTS = {
    "span": (
        ("A/GLU`37/O", "B/VAL`69/N", 3.02),
        ("A/ASP`38/OD1", "B/THR`68/OG1", 2.63),
        ("A/SER`39/N", "B/ARG`67/O", 3.05),
    ),
    "metal_links": (
        ("A/ZN`202/ZN", "A/CYS`140/SG", 2.25),
        ("A/ZN`202/ZN", "A/HIS`157/NE2", 2.07),
        ("A/ZN`202/ZN", "A/CYS`137/SG", 2.28),
        ("A/ZN`202/ZN", "A/HIS`153/NE2", 2.06),
    ),
    "recognition_links": (
        ("D/C`13/N3", "A/ARG`54/NH1", 3.03),
        ("D/C`13/O2", "A/ARG`54/NH2", 3.17),
        ("D/A`14/N6", "A/ILE`41/O", 2.61),
        ("D/A`14/N1", "A/ILE`41/N", 2.83),
    ),
    "base_links": (
        ("D/G`3/N1", "D/C`18/N3", 3.03),
        ("D/G`3/N2", "D/C`18/O2", 2.84),
        ("D/G`3/O6", "D/C`18/N4", 3.27),
    ),
    "contact_lines": (
        ("A/ASN`121/ND2", "A/LAQ`401/O1P", 3.09),
        ("A/THR`151/OG1", "A/LAQ`401/N1", 2.76),
        ("A/ASN`83/OD1", "A/LAQ`401/N6", 3.12),
    ),
}

MATCHED_VIEWS = (
    ("kras-raf", "interface", "strands"),
    ("kras-raf", "contact_context", "contacts"),
    ("zinc-fingers", "finger_context", "finger"),
    ("zinc-fingers", "coordination_context", "coordination"),
    ("bira", "regions", "potential"),
    ("bira", "region_context", "cutaway"),
    ("bira", "potential_context", "pocket"),
    ("bira", "cutaway", "pocket"),
    ("nucleosome", "tail_context", "core"),
    ("nova-rna", "recognition_context", "recognition"),
    ("nova-rna", "stem_context", "pair"),
    ("lpla", "pocket_context", "pocket"),
    ("lpla", "contacts_context", "contacts"),
    ("lpla", "density_context", "density"),
    ("psph", "sheet_context", "sheet"),
)


def check_image(path):
    with Image.open(path) as image:
        if image.format != "PNG" or image.mode != "RGBA" or image.size != (2400, 1800):
            raise ValueError(f"{path} must be a 2400 x 1800 transparent PNG")
        dpi = image.info.get("dpi", (0, 0))
        if not all(isclose(value, 600, abs_tol=0.02) for value in dpi):
            raise ValueError(f"{path} has unexpected resolution {dpi}")
        bounds = image.getchannel("A").getbbox()
        if not bounds or not (
            0 < bounds[0] and 0 < bounds[1] and bounds[2] < image.width and bounds[3] < image.height
        ):
            raise ValueError(f"{path} is empty or touches the image boundary")


def check_apbs():
    if (
        cmd.get_type("potential") != "object:map"
        or cmd.get_type("electrostatics") != "object:ramp"
        or cmd.get("surface_color", "chain_a") != "electrostatics"
    ):
        raise ValueError("Missing APBS map, ramp or surface coloring")
    deposited = cmd.get_coords("chain_a and name CA")
    prepared = cmd.get_coords("apbs_input and name CA")
    if (
        prepared is None
        or deposited is None
        or prepared.shape != deposited.shape
        or not np.allclose(prepared, deposited, atol=0.002, rtol=0)
    ):
        raise ValueError("The prepared APBS chain and deposited chain A are in different frames")


def check_contacts(name):
    # PyMOL can keep a measurement enabled while hiding its dashes.
    if (
        cmd.repres["dashes"] not in cmd.get_vis()[name][2]
        or cmd.get_setting_float("dash_transparency", name) >= 1
    ):
        raise ValueError(f"{name} has hidden dashes")

    # Gallery measurements use the deposited frame. A display transform
    # would move the dashes without changing their saved endpoints below.
    if cmd.get_object_ttt(name) is not None:
        raise ValueError(f"{name} has an unexpected display transform")

    # get_distance measures atoms afresh. In the partial session, object
    # data [5] holds the measurement states [2]. Our single state stores
    # the endpoints [1] as two XYZ triples per contact.
    (obj,) = cmd.get_session(name, partial=1, binary=0, compress=0)["names"]
    (state,) = obj[5][2]
    pairs = np.asarray(state[1] or []).reshape(-1, 2, 3)
    expected = CONTACTS[name]
    if len(pairs) != len(expected):
        raise ValueError(f"{name} contact count is {len(pairs)}, expected {len(expected)}")

    for first, second, length in expected:
        # KRAS shows sticks on a display copy. Match the visible endpoints
        # regardless of the order in which PyMOL stored the pair.
        points = []
        for atom in (first, second):
            coords = cmd.get_coords(
                f"{atom} and enabled and (rep sticks or rep nb_spheres)", state=1
            )
            if coords is None or len(coords) != 1:
                raise ValueError(f"{name} needs one visible {atom}")
            points.append(coords[0])
        if not any(
            np.allclose(pair, order, atol=0.002, rtol=0)
            for pair in pairs
            for order in (points, points[::-1])
        ):
            raise ValueError(f"{name} is missing the contact between {first} and {second}")
        actual = dist(*points)
        if not isclose(actual, length, abs_tol=0.005):
            raise ValueError(f"{name} {first} to {second} measures {actual:.3f}, expected {length}")


def check_panel(key):
    check_image(Path("build/gallery") / f"{key}.png")
    for selection, expected in VISIBLE_ATOMS[key].items():
        actual = cmd.count_atoms(f"({selection}) and enabled", state=1)
        if actual != expected:
            raise ValueError(f"{key} shows {actual} atoms of {selection}, expected {expected}")
    if key in VISIBLE_OBJECTS:
        name, kind = VISIBLE_OBJECTS[key]
        if name not in cmd.get_names("objects", enabled_only=1) or cmd.get_type(name) != kind:
            raise ValueError(f"{key} is missing the visible {kind} {name}")
        if kind == "object:measurement":
            check_contacts(name)
    if key in ("bira/potential", "bira/pocket"):
        check_apbs()
    if key == "lpla/density":
        # The asymmetric-unit map needs a symmetry transform. Its carved mesh
        # should be back in the ligand frame, with a 1.6 angstrom margin.
        bounds = np.array(cmd.get_extent("lipoyl_amp")) + [[-1.6], [1.6]]
        if cmd.get_type("lpla_map") != "object:map" or not np.allclose(
            cmd.get_extent("density"), bounds, atol=0.002, rtol=0
        ):
            raise ValueError("Missing map or misplaced lipoyl-AMP density mesh")


def check_gallery():
    cameras = {}
    for entry in json.loads(Path("scripts/gallery/index.json").read_text(encoding="ascii")):
        slug = entry["slug"]
        for script, panels in entry["scripts"].items():
            path = Path("build/gallery") / slug / f"{script}.pse"
            cmd.load(str(path))
            scenes = cmd.get_scene_list()
            if [name for name in scenes if name in panels] != panels:
                raise ValueError(f"{path} must include {panels} in order, found {scenes}")
            if cmd.get("scene_current_name") != panels[0]:
                raise ValueError(f"{path} should open on {panels[0]}")
            for scene in scenes:
                cmd.scene(scene, "recall", animate=0)
                if cmd.get("scene_current_name") != scene:
                    raise ValueError(f"{path} could not recall {scene}")
                cameras[slug, scene] = cmd.get_view()
                if scene in panels:
                    check_panel(f"{slug}/{scene}")
            print(f"Checked {path} and its {len(scenes)} scenes")

    for slug, first, second in MATCHED_VIEWS:
        if not np.allclose(cameras[slug, first], cameras[slug, second], atol=1e-4, rtol=0):
            raise ValueError(f"{slug} cameras must match for {first} and {second}")
    if not np.allclose(
        cameras["lpla", "contacts"][:9], cameras["lpla", "density"][:9], atol=1e-4, rtol=0
    ):
        raise ValueError("LplA contacts and density must share the same orientation")


print("PyMOL", cmd.get_version()[0])
check_gallery()
print("Gallery verification passed", flush=True)
