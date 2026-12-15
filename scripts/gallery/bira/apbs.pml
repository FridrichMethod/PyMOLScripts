# Run bash scripts/gallery/bira/prepare_apbs.sh before opening this script.
@scripts/gallery/bira/chain.pml
load build/gallery/bira/2ewn-A/2ewn.pqr, apbs_input
load build/gallery/bira/2ewn-A/2ewn.dx, potential
disable apbs_input
disable potential

# Map the potential to the same deposited surface as in surface.pml.
ramp_new electrostatics, potential, [-5, 0, 5], [red, white, blue]
set surface_color, electrostatics, chain_a
show surface, chain_a
view exterior, recall, animate=0
disable electrostatics
scene potential, store, Surface potential (kT/e)   red -5   white 0   blue +5
png build/gallery/bira/potential.png, width=2400, height=1800, dpi=600, ray=1

# Open a window at 113-125 and 213-222. Keep the potential on the central surface.
view interior, recall, animate=0
scene potential_context, store, Surface potential (kT/e)   red -5   white 0   blue +5
hide surface, n_region or c_region or foreground
show cartoon, n_region or c_region
show spheres, analog
scene pocket, store, Red -5 / white 0 / blue +5 kT/e on the surface only. BTX excluded from APBS.
png build/gallery/bira/pocket.png, width=2400, height=1800, dpi=600, ray=1

scene potential, recall, animate=0
save build/gallery/bira/apbs.pse
