# DNA around histones

[Gallery](../../../README.md#gallery) &middot; [PDB 1KX5](https://www.rcsb.org/structure/1KX5) &middot; [view.pml](view.pml) &middot; [Replay](#replay)

A 147-base-pair DNA duplex winds around eight histones. Both views use
the same coordinates.

[![Peach and coral DNA surfaces wrap around four pairs of histones in shades of green, blue and violet.](../../../assets/gallery/nucleosome/core.png)](../../../assets/gallery/nucleosome/core.png)

**Follow the wrap.** The surface comes from the DNA alone. Peach marks chain I
and coral marks chain J. To expose the core, the cartoon hides the following
N-terminal segments in author numbering.

| Histone | Chains | Hidden residues |
| --- | --- | --- |
| H3 | A and E | 1-38 |
| H4 | B and F | 1-19 |
| H2A | C and G | 1-12 |
| H2B | D and H | 1-27 |

[![Oblique view of both DNA strands with the histone tails extending beyond the duplex.](../../../assets/gallery/nucleosome/duplex.png)](../../../assets/gallery/nucleosome/duplex.png)

**Trace the duplex.** An oblique view reveals the individual bases and all
modeled histone tails. A deeper peach keeps the thin backbone of chain I
visible. Both panels omit water and ions.

In the [deposited coordinates](https://files.rcsb.org/download/1KX5.cif),
114 histone alpha carbons have zero occupancy, including 17 retained in
the core view. Treat their positions as illustrative. Residues -2 through 0
of chains D and H have no coordinates.

## Replay

Run the [PyMOL script](view.pml) from the repository root. The first run fetches
the coordinates.

```sh
pymol -kcqy -d "@configs/.pymolrc" scripts/gallery/nucleosome/view.pml
```

Open `build/gallery/nucleosome/view.pse` to switch between scenes. Compare
`tail_context` and `core` without moving the camera, or choose `full_particle`
to fit the extended tails. The same directory contains both transparent PNGs
at 2400 x 1800 pixels and 600 dpi.

**Try an edit.** Change `champagne` to `marmalade` in the first
`set surface_color` command to deepen the peach on chain I.
