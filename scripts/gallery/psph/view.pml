# 6HYJ | Human phosphoserine phosphatase, author chain A.
# SEP 301 is a separate molecule (occupancy 0.46). Use alt A of Met52.
@scripts/gallery/common/setup.pml
fetch 6hyj, psph, type=cif, path=build/gallery/inputs, async=0
# Name the protein and its two small neighbors so each can be styled separately.
select fold, psph and chain A and polymer.protein and present and not hetatm and alt ''+A
select phosphoserine, psph and chain A and resn SEP and resi 301
select calcium_ion, psph and chain A and resn CA and resi 302
# Sheet AA1 in the deposited structure spans six separate sequence ranges.
select central_sheet, fold and resi 16-20+104-112+130-133+174-178+192-196+211-213
deselect

# Trace the modeled chain from violet at residue 4 to pink at the C terminus.
hide everything, all
show cartoon, fold
spectrum count, iris marine_blue lagoon foam apricot shell hibiscus, fold and elem C, byres=1
color honey, phosphoserine and elem C
show spheres, phosphoserine or calcium_ion
# The saved camera fixes the angle and framing when you change the colors.
set_view ( \
       0.05791451,   -0.35291412,    0.93386161, \
       0.86483657,   -0.44955015,   -0.22352260, \
       0.49870190,    0.82058293,    0.27917755, \
       0.00000000,    0.00000000, -124.93956757, \
      11.58677387,  162.97349548,   13.40687370, \
      81.43956757,  168.43955994,   20.00000000 )
scene fold, store
png build/gallery/psph/fold.png, width=2400, height=1800, dpi=600, ray=1

# Turn toward the six strands of the central sheet and isolate them in place.
hide spheres, phosphoserine
show sticks, phosphoserine
set_view ( \
      -0.30596438,    0.45093521,   -0.83847672, \
      -0.68702012,   -0.71427995,   -0.13344473, \
      -0.65908206,    0.53522104,    0.52834576, \
       0.00000000,    0.00000000,  -75.68299866, \
       9.31117535,  159.02751160,   14.66627121, \
      37.68299866,  113.68299866,   20.00000000 )
scene sheet_context, store
hide cartoon, fold and not central_sheet
scene sheet, store
png build/gallery/psph/sheet.png, width=2400, height=1800, dpi=600, ray=1

scene fold, recall, animate=0
save build/gallery/psph/view.pse
