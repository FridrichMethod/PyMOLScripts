# Color the surface of BirA chain A by sequence region.
@scripts/gallery/bira/chain.pml

# Calculate each end on a full copy of chain A. A uniform color on each copy
# keeps the hidden loops from tinting the cut edges in the second view.
create n_shell, chain_a
create c_shell, chain_a
hide everything, n_shell or c_shell
set surface_color, marine_blue, n_shell
set surface_color, shell, c_shell

set surface_color, marine_blue, n_region
set surface_color, foam, middle
set surface_color, shell, c_region
set surface_color, hibiscus, foreground and resi 113-125
set surface_color, iris, foreground and resi 213-222
show surface, chain_a
view exterior, recall, animate=0
scene regions, store
png build/gallery/bira/regions.png, width=2400, height=1800, dpi=600, ray=1

# Replace the central surface with cartoon and omit the two highlighted loops.
view interior, recall, animate=0
scene region_context, store
hide surface, chain_a
show surface, n_shell in n_region
show surface, c_shell in c_region
show cartoon, middle and not foreground
show spheres, analog
scene cutaway, store
png build/gallery/bira/cutaway.png, width=2400, height=1800, dpi=600, ray=1

scene regions, recall, animate=0
save build/gallery/bira/surface.pse
