# Load the deposited complex and share both cameras across the two color schemes.
@scripts/gallery/common/setup.pml
fetch 2ewn, bira, type=cif, path=build/gallery/inputs, async=0

# Give chain A its own surface. Keep the deposited complex intact for BTX.
create chain_a, bira and chain A and polymer.protein and present
select analog, bira and chain A and resi 501 and resn BTX
select n_region, chain_a and resi 3-61
select middle, chain_a and resi 62-270
select c_region, chain_a and resi 271-320
select foreground, chain_a and resi 113-125+213-222
deselect
hide everything, all
color marine_blue, n_region and elem C
color foam, middle and elem C
color lagoon, middle and ss S and elem C
color shell, c_region and elem C
color honey, analog and elem C

set_view ( \
       0.06610435,    0.98714465,   -0.14551847, \
      -0.49854752,   -0.09365393,   -0.86178845, \
      -0.86433822,    0.12951584,    0.48594758, \
       0.00000000,    0.00000000, -187.28050232, \
       4.44348526,   47.52848053,  -39.13751984, \
     134.28050232,  240.28050232,   20.00000000 )
view exterior, store
set_view ( \
      -0.57359761,    0.81408715,    0.09081773, \
      -0.41185713,   -0.19078660,   -0.89105231, \
      -0.70806742,   -0.54850942,    0.44472232, \
       0.00000000,    0.00000000, -184.48794556, \
      -1.44196236,   45.91686249,  -39.26692963, \
     131.48794556,  237.48794556,   20.00000000 )
view interior, store
