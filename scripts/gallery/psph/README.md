# From fold to sheet

[Gallery](../../../README.md#gallery) &middot; [PDB 6HYJ](https://www.rcsb.org/structure/6HYJ) &middot; [view.pml](view.pml) &middot; [Replay](#replay)

In human phosphoserine phosphatase, residues 16-20 (blue) and 174-178
(peach) sit side by side in a parallel beta sheet. Use the colors to find
both strands in the fold.

| Chain A | Central sheet |
| --- | --- |
| [![Violet-to-pink cartoon of phosphoserine phosphatase with the ligand and calcium shown as spheres](../../../assets/gallery/psph/fold.png)](../../../assets/gallery/psph/fold.png) | [![Six parallel beta strands beside phosphoserine sticks and a green calcium sphere](../../../assets/gallery/psph/sheet.png)](../../../assets/gallery/psph/sheet.png) |

**Fold.** Follow the chain from violet at residue 4, the first modeled
residue, to pink at the C terminus. The view uses conformer A of Met52.
Phosphoserine (SEP 301, occupancy 0.46) is a separate molecule next to the
green calcium ion (302).

**Sheet.** The camera turns toward the six strands. Phosphoserine switches
to sticks. The rest of the protein cartoon is hidden, keeping residues
16-20, 104-112, 130-133, 174-178, 192-196 and 211-213 in place.

## Replay

From the repository root, run this command with PyMOL on your path.
The first run downloads the coordinates.

```sh
pymol -kcqy -d "@configs/.pymolrc" scripts/gallery/psph/view.pml
```

Open `build/gallery/psph/view.pse` in PyMOL. Switch between the
`sheet_context` and `sheet` scenes to hide or restore the surrounding
cartoon with the camera fixed. The two PNGs are in the same directory.

**Try one edit.** In [view.pml](view.pml), add the line below immediately
after `spectrum count` and rerun the command. The peach strand next to the
blue one turns purple in both views.

```pml
color hyacinth, central_sheet and resi 174-178 and elem C
```
