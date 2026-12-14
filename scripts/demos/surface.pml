# BirA | Surface regions and the corepressor analog BTX in 2EWN.
@scripts/demos/common/bira.pml
set surface_color, marine_blue, n_region
set surface_color, foam, middle
set surface_color, shell, c_region
set surface_color, hibiscus, foreground and resi 113-125
set surface_color, iris, foreground and resi 213-222
show surface, chain_a
view exterior, recall, animate=0
scene region_surface, store
png assets/demo_surface.png, width=2400, height=1800, dpi=600, ray=1

# Replace the central surface with cartoons and omit the two highlighted loops.
view interior, recall, animate=0
scene region_context, store
hide surface, middle
show cartoon, middle and not foreground
show spheres, analog
scene region_cutaway, store
png assets/demo_surface_detail.png, width=2400, height=1800, dpi=600, ray=1

scene region_surface, recall, animate=0
save build/demos/surface.pse
