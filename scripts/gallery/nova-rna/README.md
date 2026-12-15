# An RNA hairpin

[Gallery](../../../README.md#gallery) &middot; [PDB 1EC6](https://www.rcsb.org/structure/1EC6) &middot; [view.pml](view.pml) &middot; [Replay](#replay)

The NOVA-2 KH3 domain recognizes the
[UCAC sequence in an RNA loop](https://pubmed.ncbi.nlm.nih.gov/10676814/).
Follow the RNA (author chain D) from teal nucleotides 1-10 to peach
nucleotides 11-20.
The blue and violet ribbons belong to the protein (author chain A).

<p align="center">
  <a href="../../../assets/gallery/nova-rna/hairpin.png"><img src="../../../assets/gallery/nova-rna/hairpin.png" width="600" alt="NOVA-2 KH3 beside the teal and peach RNA hairpin"></a>
</p>

## Protein contacts in the loop

The two central bases of UCAC (12-15) make different contacts. C13 faces
the Arg54 side chain on the left. A14 faces the Ile41 backbone on the right.
The view keeps only these two nucleotides, the Arg54 side chain, the
backbone of residues 40-42 and a cartoon of residues 52-58.

<p align="center">
  <a href="../../../assets/gallery/nova-rna/recognition.png"><img src="../../../assets/gallery/nova-rna/recognition.png" width="600" alt="Four dashed distances from peach C13 and A14 to blue Arg54 and Ile41 above a beta strand"></a>
</p>

| RNA atom | Protein atom | Heavy-atom distance |
| --- | --- | ---: |
| C13 N3 | Arg54 NH1 | 3.03 &Aring; |
| C13 O2 | Arg54 NH2 | 3.17 &Aring; |
| A14 N6 | Ile41 O | 2.61 &Aring; |
| A14 N1 | Ile41 N | 2.83 &Aring; |

## Base pairing in the stem

Farther down the stem, the dashes trace the three Watson-Crick contacts
listed in 1EC6 for G3 and C18. Only these two nucleotides are visible.

<p align="center">
  <a href="../../../assets/gallery/nova-rna/pair.png"><img src="../../../assets/gallery/nova-rna/pair.png" width="600" alt="Three dashed contacts across the teal G3 and peach C18 base pair"></a>
</p>

## Replay

Run from the repository root with PyMOL on your path. The first run fetches 1EC6.

```sh
pymol -kcqy -d "@configs/.pymolrc" scripts/gallery/nova-rna/view.pml
```

Open `build/gallery/nova-rna/view.pse` and switch between `recognition_context`
and `recognition` to see the same site before and after isolation. Try
`show sticks, ucac` in the latter scene to bring U12 and C15 back into view.
