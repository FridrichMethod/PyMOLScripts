# Zif268 with DNA (1AAY). Chain and residue IDs use author numbering.
@scripts/gallery/common/setup.pml
fetch 1aay, fingers, type=cif, path=build/gallery/inputs, async=0
hide everything, all

# Display conformer A where the two alternate positions have equal occupancy.
select zif, fingers and chain A and polymer.protein and alt ''+A
select helixdna, fingers and chain B+C and polymer.nucleic
select zn3, fingers and chain A and resn ZN and resi 201-203
color wisteria, zif and elem C
color hyacinth, zif and ss S and elem C
color bay, helixdna and chain B and elem C
color dew, helixdna and chain C and elem C
set cartoon_color, bay, helixdna and chain B
set cartoon_color, dew, helixdna and chain C
color zinc_gold, zn3
show cartoon, zif or helixdna
show spheres, zn3

# Keep the original cartoon color at CA when darkening the coordinating residues.
select zf_side, zif and resi 107+112+125+129+137+140+153+157+165+168+181+185 and (sidechain or name CA)
color graphite, zf_side and elem C and not name CA
show sticks, zf_side
select zn202, zn3 and resi 202
select middle_site, zf_side and resi 137+140+153+157
select zinc_donors, middle_site and ((resn CYS and name SG) or (resn HIS and name NE2))
deselect

set_view ( \
      -0.2252388448,    0.8609281182,    0.4561470449, \
      -0.8521190882,   -0.4010685682,    0.3362094462, \
       0.4723985195,   -0.3129642010,    0.8239496946, \
       0.0000000000,    0.0000000000, -121.9094161987, \
       4.8447704315,   13.6198196411,   45.9090499878, \
      88.2088546753,  155.6099853516,   20.0000000000 )
scene complex, store
png build/gallery/zinc-fingers/complex.png, width=2400, height=1800, dpi=600, ray=1

# Isolate the middle finger in a session scene before moving to its metal site.
set_view ( \
       0.9899484515,  -0.1384513676,  -0.0288669094, \
       0.1300669909,   0.8111000657,   0.5702624321, \
      -0.0555396527,  -0.5682850480,   0.8209552169, \
       0.0000000000,   0.0000000000, -52.7048377991, \
      12.3409652710,   4.8378605843,  45.3851051331, \
      36.3975753784,  69.0121002197,  20.0000000000 )
scene finger_context, store
hide cartoon, helixdna or (zif and not resi 135-158)
hide sticks, zf_side and not middle_site
hide spheres, zn3 and not zn202
scene finger, store

# Return to the complete complex and preserve that context at the closer scale.
scene complex, recall, animate=0
set_view ( \
       0.9533084631,   0.2728365958,   0.1294724941, \
      -0.0005276799,   0.4302235842,  -0.9027222395, \
      -0.3019977510,   0.8605043888,   0.4102797806, \
       0.0000000000,   0.0000000000, -20.4461345673, \
      16.2495918274,   5.3321151733,  44.7931289673, \
       5.8529710769,  35.0392990112,  20.0000000000 )
scene coordination_context, store
hide cartoon, zif or helixdna
hide sticks, zf_side and not middle_site
hide spheres, zn3

# Only the four donor atoms in _struct_conn records metalc5 through metalc8.
# The smaller nonbonded sphere leaves all four distance markers visible.
show nb_spheres, zn202
distance metal_links, zn202, zinc_donors, 2.4, label=0
color hyacinth, metal_links
scene coordination, store
png build/gallery/zinc-fingers/coordination.png, width=2400, height=1800, dpi=600, ray=1

scene complex, recall, animate=0
save build/gallery/zinc-fingers/view.pse
