# Ligand density

[Gallery](../../../README.md#gallery) &middot; [PDB 3A7R](https://www.rcsb.org/structure/3A7R) &middot; [view.pml](view.pml) &middot; [Replay](#replay) &middot; **[Full-size density image](../../../assets/gallery/lpla/density.png)**

Follow lipoyl-AMP from the pocket of *E. coli* lipoate-protein ligase A
to the electron density around the ligand. The two yellow sulfur atoms
mark the lipoyl ring. Teal marks the ligand carbons throughout.

## The pocket

[![Lipoyl-AMP framed by mint helices and pale blue strands of LplA](../../../assets/gallery/lpla/pocket.png)](../../../assets/gallery/lpla/pocket.png)

The cutaway keeps the cartoon for chain A residues 42-56, 66-74, 96-104,
117-121, 138-141, 157-165 and 196-207. Peach marks the carbons of three
nearby side chains. Recall `pocket_context` to restore the rest of the
backbone at this angle.

## Three contacts

[![Three peach side chains near lipoyl-AMP with purple dashed distances](../../../assets/gallery/lpla/contacts.png)](../../../assets/gallery/lpla/contacts.png)

With the cartoon hidden, read the heavy-atom distances from top to bottom.
The ligand is LAQ 401 in chain A.

| LplA atom | Ligand atom | Distance (angstroms) |
| --- | --- | ---: |
| Asn121 ND2 | O1P | 3.09 |
| Thr151 OG1 | N1 | 2.76 |
| Asn83 OD1 | N6 | 3.12 |

## Electron density

[![Blue 2Fo-Fc mesh around the complete lipoyl-AMP molecule](../../../assets/gallery/lpla/density.png)](../../../assets/gallery/lpla/density.png)

**[Inspect the mesh at 2400 x 1800 pixels](../../../assets/gallery/lpla/density.png)**

The closer view keeps the same orientation and hides the side chains and
dashes. The blue mesh follows the [PDBe 2Fo-Fc map](https://www.ebi.ac.uk/pdbe/coordinates/files/3a7r.ccp4)
at 1 sigma within 1.6 angstroms of the ligand. To keep the mask inside the
grid, the script applies crystal symmetry to a temporary ligand copy and
then transforms the mesh back to the deposited coordinates.

## Replay

Run from the repository root with PyMOL on your path.

```sh
pymol -kcqy -d "@configs/.pymolrc" scripts/gallery/lpla/view.pml
```

The first run downloads the coordinates and map to `build/gallery/inputs/`.
Open `build/gallery/lpla/view.pse` to switch scenes. The three PNGs are in
the same directory.

To try a stricter density contour, recall `density` and enter
`isolevel density, 1.5` in PyMOL. Set it back to `1.0` to compare.
