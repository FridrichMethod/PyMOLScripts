# Three zinc fingers

[Gallery](../../../README.md#gallery) &middot; [PDB 1AAY](https://www.rcsb.org/structure/1AAY) &middot; [view.pml](view.pml) &middot; [Replay](#replay)

The three fingers of Zif268 follow the curve of DNA. Each gold zinc ion
sits between two cysteines and two histidines in a single finger.

[![Lavender Zif268 wraps around teal and mint DNA with three gold zinc ions visible.](../../../assets/gallery/zinc-fingers/complex.png)](../../../assets/gallery/zinc-fingers/complex.png)

**Complex.** Author chain A contains Zif268 residues 103-187. Chains B and C
form the DNA duplex. The uppermost ion is Zn202 in the middle finger.

[![Purple dashes link Zn202 to two yellow sulfur atoms and two blue ring nitrogens.](../../../assets/gallery/zinc-fingers/coordination.png)](../../../assets/gallery/zinc-fingers/coordination.png)

**Coordination.** The close-up keeps only Zn202 and the four coordinating
side chains with their alpha carbons. A smaller zinc sphere makes the four
dashed contacts visible. They follow records `metalc5` through `metalc8`
in the [coordinate file](https://files.rcsb.org/download/1AAY.cif).

| Position | Donor atom | Distance to zinc (angstroms) |
| --- | --- | ---: |
| Top | Cys140 SG | 2.25 |
| Right | His157 NE2 | 2.07 |
| Bottom | Cys137 SG | 2.28 |
| Left | His153 NE2 | 2.06 |

## Replay

Run [view.pml](view.pml) from the repository root with PyMOL on your path.
The first run fetches the coordinates.

```sh
pymol -kcqy -d "@configs/.pymolrc" scripts/gallery/zinc-fingers/view.pml
```

Open `build/gallery/zinc-fingers/view.pse` and recall `finger` to see
residues 135-158 of chain A around Zn202. The two `_context` scenes
restore the full complex at the corresponding close-up angles.

Try changing `color graphite, zf_side and elem C and not name CA` to
`color cornflower, zf_side and elem C and not name CA`. Keeping the alpha
carbons out of this selection preserves the lavender helix color.
