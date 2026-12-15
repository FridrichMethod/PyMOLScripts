# Inside the BirA pocket

[Gallery](../../../README.md#gallery) &middot; [PDB 2EWN](https://www.rcsb.org/structure/2EWN) &middot; [surface.pml](surface.pml) &middot; [apbs.pml](apbs.pml) &middot; [Replay](#replay)

Two loops cover the corepressor analog biotinol-5'-AMP
([BTX](https://www.rcsb.org/ligand/BTX) 501). Both cutaways hide residues
113-125 and 213-222 of *E. coli* BirA chain A to reveal BTX as spheres with
gold carbons. Compare the rows within each column at the same angle and scale.

| Exterior | Pocket |
| :---: | :---: |
| [![BirA surface with pink and violet loops in the mint center](../../../assets/gallery/bira/regions.png)](../../../assets/gallery/bira/regions.png) | [![BTX inside the central cartoon between two solid terminal regions](../../../assets/gallery/bira/cutaway.png)](../../../assets/gallery/bira/cutaway.png) |
| [![Calculated electrostatic potential across the chain A surface](../../../assets/gallery/bira/potential.png)](../../../assets/gallery/bira/potential.png) | [![BTX in the blue pocket between two terminal cartoons](../../../assets/gallery/bira/pocket.png)](../../../assets/gallery/bira/pocket.png) |

**Top row.** Blue (3-61) and peach (271-320) flank the mint center (62-270).
Pink marks residues 113-125 and violet marks 213-222. In the cutaway, the
center switches to cartoon. Each end uses a separate copy of chain A so the
hidden loops do not tint the edges of its surface.

**Bottom row.** The center retains its surface and the ends switch to cartoon.
PyMOL [samples the potential](https://pymolwiki.org/index.php/Surface_ramp_above_mode)
one solvent radius (1.4 angstroms) above the molecular surface. White marks
zero. The scale saturates at **-5 kT/e (red)** and **+5 kT/e (blue)**.

APBS used the linearized Poisson-Boltzmann equation with AMBER charges and radii for
chain A alone at 0.150 M ionic strength and 298.15 K. BTX marks the ligand
position and was excluded from the calculation. PDB2PQR supplied five missing
heavy atoms of Glu320 for APBS. The surface uses the deposited coordinates.

## Replay

Run [surface.pml](surface.pml) from the repository root with PyMOL on your
path. The first run downloads the coordinates.

```sh
pymol -kcqy -d "@configs/.pymolrc" scripts/gallery/bira/surface.pml
```

For [apbs.pml](apbs.pml), [prepare the map](prepare_apbs.sh) with Bash, curl,
awk, PDB2PQR 3.x and APBS, then render the second row.

```sh
bash scripts/gallery/bira/prepare_apbs.sh &&
  pymol -kcqy -d "@configs/.pymolrc" scripts/gallery/bira/apbs.pml
```

Open `build/gallery/bira/surface.pse` or `build/gallery/bira/apbs.pse`.
Switch from `region_context` to `cutaway` or from `potential_context` to
`pocket` to see which parts disappear without moving the camera.

**Try it.** To see individual bonds in BTX, replace
`show spheres, analog` with `show sticks, analog` in either script and rerun it.
