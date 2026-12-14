# BirA | Run bash scripts/apbs/prepare_apbs.sh 2ewn A first.
# The field comes from chain A alone. BTX is a positional reference only.
@scripts/demos/common/bira.pml
load scripts/apbs/2ewn.pqr, apbs_input
load scripts/apbs/2ewn.dx, potential
disable apbs_input
disable potential

# Map the potential in kT/e onto the same surface used in surface.pml.
ramp_new electrostatics, potential, [-5, 0, 5], [red, white, blue]
set surface_color, electrostatics, chain_a
show surface, chain_a
view exterior, recall, animate=0
disable electrostatics
scene potential_surface, store, Surface potential (kT/e)   red -5   white 0   blue +5
png assets/demo_apbs.png, width=2400, height=1800, dpi=600, ray=1

# Show the central surface through a window in residues 113-125 and 213-222.
# The terminal regions switch to cartoons in their original component colors.
view interior, recall, animate=0
scene potential_context, store, Surface potential (kT/e)   red -5   white 0   blue +5
hide surface, n_region or c_region or foreground
show cartoon, n_region or c_region
show spheres, analog
scene potential_cutaway, store, Red -5 / white 0 / blue +5 kT/e on the surface only. BTX excluded from APBS.
png assets/demo_apbs_detail.png, width=2400, height=1800, dpi=600, ray=1

scene potential_surface, recall, animate=0
save build/demos/apbs.pse
