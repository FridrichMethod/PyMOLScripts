# 6XHB | Wild-type KRAS and the tandem RBD and CRD of RAF1, author numbering.
@scripts/gallery/common/setup.pml
fetch 6xhb, tandem, type=cif, path=build/gallery/inputs, async=0
hide everything, all

# Keep the higher-occupancy conformer at each split site in this structure.
# Clear alternate labels only on the display copy. B95 is modified (CAF).
create primary_view, tandem and (polymer.protein or resn CAF) and present and (alt '' or q > 0.5)
alter primary_view, alt=''
sort primary_view
select kras, primary_view and chain A
select raf, primary_view and chain B
select rbd, raf and resi 55-131
select crd, raf and resi 138-188
select gnp_site, tandem and chain A and resi 201 and resn GNP
select magnesium, tandem and chain A and resi 202 and resn MG
select zinc_sites, tandem and chain B and resi 203+204 and resn ZN
select zn_neighbors, crd and resi 139+152+155+165+168+173+176+184 and (sidechain or name CA)

# Teal and blue mark adjacent strands of sheet AA1. A64-65 lack coordinates.
select seam_a, kras and resi 38-46
select seam_b, rbd and resi 66-71
show cartoon, kras or raf
show sticks, gnp_site or zn_neighbors
show spheres, magnesium or zinc_sites
color pearl, kras and elem C
color periwinkle, raf and elem C
color wisteria, crd and elem C
color dew, kras and resi 30-37 and elem C
color champagne, kras and resi 69-76 and elem C
color shell_rose, kras and resi 60-68 and elem C
color bay, seam_a and elem C
color cornflower, seam_b and elem C
color graphite, gnp_site and elem C
color bay, magnesium
color zinc_gold, zinc_sites
color hyacinth, zn_neighbors and elem C and not name CA

# Calculate the surface on RAF1 alone. Show only RBD residues near KRAS.
select rbd_rim, byres (rbd within 5 of kras)
create raf_surface, raf
hide everything, raf_surface
select patch, raf_surface in rbd_rim
set surface_color, periwinkle, raf_surface
set surface_color, cornflower, patch and resi 66-71
show surface, patch
deselect
set_view ( \
       0.7222695351,    0.6914649010,    0.0142451450, \
       0.4501044750,   -0.4855953455,    0.7494018078, \
       0.5251024961,   -0.5348583460,   -0.6619622111, \
       0.0000000000,    0.0000000000, -176.6242675781, \
      35.9182014465,   45.3345031738,   24.2144489288, \
     138.4103698730,  214.8381652832,   20.0000000000 )
scene interface, store
png build/gallery/kras-raf/interface.png, width=2400, height=1800, dpi=600, ray=1

# Reveal the antiparallel strands without moving the camera.
hide surface, patch
scene strands, store
png build/gallery/kras-raf/strands.png, width=2400, height=1800, dpi=600, ray=1

# Keep only two short backbones and the Asp38 and Thr68 side chains.
select window, (kras and resi 37-40) or (rbd and resi 66-69)
create atoms_in_front, window and ((name N+CA+O+C) or resi 38+68)
hide everything, atoms_in_front
deselect
set_view ( \
      -0.9947606921,   -0.0927349031,    0.0430283472, \
       0.0011011660,    0.4111490846,    0.9115675092, \
      -0.1022251993,    0.9068388343,   -0.4088928401, \
       0.0000000000,    0.0000000000,  -35.1344375610, \
      44.3284492493,   42.0147933960,   24.0714473724, \
      15.4755029678,   54.7933692932,   20.0000000000 )
scene contact_context, store
hide everything, all
show sticks, atoms_in_front
color bay, atoms_in_front and chain A and elem C
color cornflower, atoms_in_front and chain B and elem C
distance span, (kras and resi 37 and name O), (raf and resi 69 and name N), 3.5, label=0
distance span, (kras and resi 38 and name OD1), (raf and resi 68 and name OG1), 3.5, label=0
distance span, (kras and resi 39 and name N), (raf and resi 67 and name O), 3.5, label=0
color hyacinth, span
scene contacts, store
png build/gallery/kras-raf/contacts.png, width=2400, height=1800, dpi=600, ray=1

scene interface, recall, animate=0
save build/gallery/kras-raf/view.pse
