# Nucleosome core particle, PDB 1KX5. All chain IDs use author numbering.
@scripts/gallery/common/setup.pml
fetch 1kx5, nucleosome, type=cif, path=build/gallery/inputs, async=0
hide everything, all
select histones, nucleosome and chain A+B+C+D+E+F+G+H and polymer.protein and present
select wrapped, nucleosome and chain I+J and polymer.nucleic and present
select tails, histones and ((chain A+E and resi 1-38) or (chain B+F and resi 1-19) or (chain C+G and resi 1-12) or (chain D+H and resi 1-27))
select spool, (histones and name CA) or wrapped
deselect

# H3, H4, H2A and H2B each occur twice. Keep each pair the same color.
color dew, histones and chain A+E and elem C
color bay, histones and chain B+F and elem C
color periwinkle, histones and chain C+G and elem C
color wisteria, histones and chain D+H and elem C
show cartoon, histones

# Give DNA its own surface so histone colors cannot bleed into the grooves.
create dna_surface, wrapped
hide everything, dna_surface
set surface_color, champagne, dna_surface
set surface_color, shell_rose, dna_surface and chain J
show surface, dna_surface
set_view ( \
       0.8386405706,    0.5173122883,   -0.1704993397, \
      -0.5446634293,    0.7992637157,   -0.2540064454, \
       0.0048732832,    0.3058848977,    0.9520560503, \
       0.0000000000,    0.0000000000, -327.4299621582, \
      45.2723083496,   92.4039764404,    3.8419437408, \
     268.8963317871,  385.9635925293,   20.0000000000 )
view core_frame, store
zoom spool, 5, complete=1, animate=0
scene full_particle, store
view core_frame, recall, animate=0
scene tail_context, store
hide cartoon, tails
scene core, store
png build/gallery/nucleosome/core.png, width=2400, height=1800, dpi=600, ray=1

# Restore all modeled tails, including coordinates deposited at zero occupancy.
# Deepen the peach on strand I to keep its thin backbone visible on white.
hide surface, dna_surface
color marmalade, wrapped and chain I and elem C
color shell_rose, wrapped and chain J and elem C
set cartoon_color, marmalade, wrapped and chain I
set cartoon_color, shell_rose, wrapped and chain J
show cartoon, tails or wrapped
set_view ( \
      -0.9608624578,    0.1147768497,    0.2521297634, \
       0.1874631941,   -0.4006960988,    0.8968277574, \
       0.2039625049,    0.9089933038,    0.3634974360, \
       0.0000000000,    0.0000000000, -282.5370927690, \
      52.9032135010,  102.3906784058,   11.8265686035, \
     190.0888276933,  374.9853578447,   20.0000000000 )
scene duplex, store
png build/gallery/nucleosome/duplex.png, width=2400, height=1800, dpi=600, ray=1

scene core, recall, animate=0
save build/gallery/nucleosome/view.pse
