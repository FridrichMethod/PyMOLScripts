# E. coli lipoate-protein ligase A with lipoyl-AMP (LAQ 401).
@scripts/gallery/common/setup.pml
fetch 3a7r, lpla, type=cif, path=build/gallery/inputs, async=0
fetch 3a7r, lpla_map, type=2fofc, path=build/gallery/inputs, async=0

select protein_a, lpla and chain A and polymer.protein and present
select lipoyl_amp, lpla and chain A and resn LAQ and resi 401
select side_chains, protein_a and resi 83+121+151 and (sidechain or name CA)
select pocket_wall, protein_a and resi 42-56+66-74+96-104+117-121+138-141+157-165+196-207
hide everything, all
color pearl, protein_a and elem C
color periwinkle, protein_a and ss S and elem C
color dew, protein_a and ss H and elem C
color shell, side_chains and elem C
color lagoon, lipoyl_amp and elem C
show cartoon, protein_a
show sticks, lipoyl_amp or side_chains

# Three heavy-atom distances, ordered from top to bottom in the contacts panel.
distance contact_lines, (side_chains and resi 121 and name ND2), (lipoyl_amp and name O1P), 3.3, label=0
distance contact_lines, (side_chains and resi 151 and name OG1), (lipoyl_amp and name N1), 3.3, label=0
distance contact_lines, (side_chains and resi 83 and name OD1), (lipoyl_amp and name N6), 3.3, label=0
color iris, contact_lines

# In P 61 2 2, (-x, -y, z + 1/2) places the entire mask inside the map grid.
# Apply that symmetry operation to a copy, then invert it on the mesh only.
# Half of the crystallographic c axis is 110.626 angstroms in 3A7R.
create mesh_mask, lipoyl_amp
alter_state 1, mesh_mask, (x,y,z)=(-x,-y,z+110.626)
isomesh density, lpla_map, 1.0, mesh_mask, carve=1.6
delete mesh_mask
rotate z, 180, object=density, origin=[0,0,0], camera=0
translate [0,0,-110.626], object=density, camera=0
color marine_blue, density
disable density
disable lpla_map
deselect

set_view ( \
       0.53515899,   -0.66618323,    0.51942736, \
      -0.20348786,    0.49512002,    0.84465903, \
      -0.81987655,   -0.55772400,    0.12940772, \
       0.00000000,    0.00000000, -180.32600403, \
      -7.04837704,  -44.75360107,   12.26342583, \
     125.32600403,  235.32600403,   20.00000000 )
scene lpla_fold, store

# Frame LAQ with part of the backbone and keep all three side chains visible.
set_view ( \
       0.378412753,   -0.922223747,   -0.079417527, \
       0.204065353,   -0.000569731,    0.978957117, \
      -0.902862728,   -0.386656255,    0.187978312, \
       0.000000000,    0.000000000,  -97.182350159, \
     -19.804130554,  -36.309043884,    9.450304985, \
      69.182350159,  125.182350159,   20.000000000 )
scene pocket_context, store
hide cartoon, protein_a and not pocket_wall
scene pocket, store
png build/gallery/lpla/pocket.png, width=2400, height=1800, dpi=600, ray=1

# A small rotation separates the sticks for the contact view.
show cartoon, protein_a
set_view ( \
       0.50000072,   -0.86214435,   -0.08189232, \
       0.23620065,    0.04478360,    0.97067177, \
      -0.83319175,   -0.50467962,    0.22603089, \
       0.00000000,    0.00000000,  -49.94562912, \
     -17.97737122,  -35.57766342,    6.53237677, \
      28.44562912,   71.44563293,   20.00000000 )
scene contacts_context, store
hide cartoon, protein_a
scene contacts, store
png build/gallery/lpla/contacts.png, width=2400, height=1800, dpi=600, ray=1

# Keep the contact orientation and zoom in on the PDBe 2Fo-Fc map.
show cartoon, protein_a
enable density
set_view ( \
       0.50000072,   -0.86214435,   -0.08189232, \
       0.23620065,    0.04478360,    0.97067177, \
      -0.83319175,   -0.50467962,    0.22603089, \
       0.00000000,    0.00000000,  -40.94511795, \
     -17.21803856,  -37.31795883,    6.49469900, \
      19.44511604,   62.44511795,   20.00000000 )
scene density_context, store
hide cartoon, protein_a
hide sticks, side_chains
disable contact_lines
scene density, store
png build/gallery/lpla/density.png, width=2400, height=1800, dpi=600, ray=1

scene pocket, recall, animate=0
save build/gallery/lpla/view.pse
