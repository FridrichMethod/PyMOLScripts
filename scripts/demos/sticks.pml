# 3A7R | E. coli lipoate-protein ligase A and lipoyl-AMP (LAQ 401).
@scripts/demos/common/setup.pml
fetch 3a7r, lpla, type=cif, path=build/demos, async=0
fetch 3a7r, lpla_map, type=2fofc, path=build/demos, async=0
select protein_a, lpla and chain A and polymer.protein and present
select lipoyl_amp, lpla and chain A and resn LAQ and resi 401
select side_chains, protein_a and resi 83+121+151 and (sidechain or name CA)
hide everything, all
color marine_blue, protein_a and elem C
color shell, side_chains and elem C
color lagoon, lipoyl_amp and elem C
show sticks, lipoyl_amp or side_chains

# The dashes mark three heavy-atom distances.
distance contacts, (side_chains and resi 83 and name OD1), (lipoyl_amp and name N6), 3.3, label=0
distance contacts, (side_chains and resi 121 and name ND2), (lipoyl_amp and name O1P), 3.3, label=0
distance contacts, (side_chains and resi 151 and name OG1), (lipoyl_amp and name N1), 3.3, label=0
color iris, contacts

# In P 61 2 2, (-x, -y, z + 1/2) places the entire mask inside the grid.
# Half the c axis is 110.626 A. Invert the operation on the mesh only.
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

show cartoon, protein_a
set_view ( \
       0.53515899,   -0.66618323,    0.51942736, \
      -0.20348786,    0.49512002,    0.84465903, \
      -0.81987655,   -0.55772400,    0.12940772, \
       0.00000000,    0.00000000, -180.32600403, \
      -7.04837704,  -44.75360107,   12.26342583, \
     125.32600403,  235.32600403,   20.00000000 )
scene lpla_fold, store

# Retain only LAQ and the three side chains in the printed pocket view.
set_view ( \
       0.50000072,   -0.86214435,   -0.08189232, \
       0.23620065,    0.04478360,    0.97067177, \
      -0.83319175,   -0.50467962,    0.22603089, \
       0.00000000,    0.00000000,  -49.94562912, \
     -17.97737122,  -35.57766342,    6.53237677, \
      28.44562912,   71.44563293,   20.00000000 )
scene pocket_context, store
hide cartoon, protein_a
scene pocket_contacts, store
png assets/demo_sticks.png, width=2400, height=1800, dpi=600, ray=1

# Same orientation, tighter framing. Show the PDBe 2Fo-Fc mesh at 1 sigma.
hide sticks, side_chains
disable contacts
enable density
set_view ( \
       0.50000072,   -0.86214435,   -0.08189232, \
       0.23620065,    0.04478360,    0.97067177, \
      -0.83319175,   -0.50467962,    0.22603089, \
       0.00000000,    0.00000000,  -40.94511795, \
     -17.21803856,  -37.31795883,    6.49469900, \
      19.44511604,   62.44511795,   20.00000000 )
scene ligand_density, store
png assets/demo_sticks_detail.png, width=2400, height=1800, dpi=600, ray=1

scene pocket_contacts, recall, animate=0
save build/demos/sticks.pse
