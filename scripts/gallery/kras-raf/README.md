# Where KRAS meets RAF1

[Gallery](../../../README.md#gallery) &middot; [PDB 6XHB](https://www.rcsb.org/structure/6XHB) &middot; [view.pml](view.pml) &middot; [Replay](#replay)

Wild-type KRAS and the RAS-binding domain of RAF1 each contribute one strand
to an [antiparallel pair](https://doi.org/10.1038/s41467-021-21422-x).
Hide the blue surface to trace the shared beta sheet across the interface.

<p align="center">
  <a href="../../../assets/gallery/kras-raf/interface.png"><img src="../../../assets/gallery/kras-raf/interface.png" width="49%" alt="Gray KRAS against a blue surface patch on RAF1, with a lavender zinc-binding domain below"></a>
  <a href="../../../assets/gallery/kras-raf/strands.png"><img src="../../../assets/gallery/kras-raf/strands.png" width="49%" alt="Same view with the surface hidden to expose adjacent teal KRAS and blue RAF1 strands"></a>
</p>

**Left.** The patch shows residues in the RAF1 RAS-binding domain (B55-131)
with at least one atom within 5 angstroms of KRAS. GNP, the nucleotide
analog at A201, appears as sticks beside magnesium (A202, teal sphere). Two zinc
ions (B203 and B204, gold) sit in the lavender cysteine-rich domain of RAF1.

**Right.** The camera stays fixed as the surface disappears. Follow the teal
strand of KRAS (A38-46) and the blue strand of RAF1 (B66-71). The pink
dashes mark missing KRAS coordinates at A64-65.

## Three contacts across the interface

<p align="center">
  <a href="../../../assets/gallery/kras-raf/contacts.png"><img src="../../../assets/gallery/kras-raf/contacts.png" width="65%" alt="Three dashed distances from the teal KRAS backbone and Asp38 to the blue RAF1 backbone and Thr68"></a>
</p>

This angle isolates the backbones of A37-40 and B66-69 and the side chains
of Asp38 and Thr68. From left to right, the dashes mark heavy-atom distances
in the crystal structure.

| KRAS (A) | RAF1 (B) | Distance (angstroms) |
| --- | --- | ---: |
| Glu37 O | Val69 N | 3.02 |
| Asp38 OD1 | Thr68 OG1 | 2.63 |
| Ser39 N | Arg67 O | 3.05 |

## Replay

Run [view.pml](view.pml) from the repository root. PyMOL fetches the
[coordinates](https://files.rcsb.org/download/6XHB.cif) on first use.

```sh
pymol -kcqy -d "@configs/.pymolrc" scripts/gallery/kras-raf/view.pml
```

Open `build/gallery/kras-raf/view.pse` and switch between `contact_context`
and `contacts` to see what the close-up omits. The script uses author
numbering, retains modified residue CAF95 of chain B and keeps the
higher-occupancy conformer at split sites on a display copy.

**Try it.** Change `within 5` to `within 4` in the `rbd_rim` selection
and rerun the script to narrow the patch without changing the camera.
