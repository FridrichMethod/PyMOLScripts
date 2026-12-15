# 1EC6 | NOVA-2 KH3 and its 20-nucleotide RNA hairpin (author chains A and D).
@scripts/gallery/common/setup.pml
fetch 1ec6, nova, type=cif, path=build/gallery/inputs, async=0
select kh3, nova and chain A and polymer.protein and present
select hairpin, nova and chain D and polymer.nucleic and present
select first_half, hairpin and resi 1-10
select second_half, hairpin and resi 11-20
select guanine, hairpin and resi 3 and resn G
select cytosine, hairpin and resi 18 and resn C
select gc_pair, guanine or cytosine
deselect

# Follow the RNA from teal to peach. Only the cartoon uses a backbone color.
hide everything, all
color marine_blue, kh3 and elem C
color iris, kh3 and ss H and elem C
color lagoon, first_half and elem C
color shell, second_half and elem C
set cartoon_color, lagoon, first_half
set cartoon_color, shell, second_half
show cartoon, kh3 or hairpin

# The three atom pairs are hydrog19-21 in the deposited _struct_conn table.
distance base_links, (guanine and name N1), (cytosine and name N3), 3.5, label=0
distance base_links, (guanine and name N2), (cytosine and name O2), 3.5, label=0
distance base_links, (guanine and name O6), (cytosine and name N4), 3.5, label=0
color iris, base_links
disable base_links

# Two contacts to the Arg54 side chain and two to the Ile41 backbone.
select ucac, hairpin and resi 12-15
select inner_bases, ucac and resi 13+14
select arg54, kh3 and resi 54 and resn ARG
select ile41, kh3 and resi 41 and resn ILE
select recognition_atoms, (arg54 and (sidechain or name CA)) or (kh3 and resi 40-42 and name N+CA+C+O)
select support, kh3 and resi 52-58
deselect

distance recognition_links, (ucac and resi 13 and name N3), (arg54 and name NH1), 3.5, label=0
distance recognition_links, (ucac and resi 13 and name O2), (arg54 and name NH2), 3.5, label=0
distance recognition_links, (ucac and resi 14 and name N6), (ile41 and name O), 3.5, label=0
distance recognition_links, (ucac and resi 14 and name N1), (ile41 and name N), 3.5, label=0
color iris, recognition_links
disable recognition_links

set_view ( \
       0.61652887,   -0.67381173,   -0.40727130, \
       0.69948339,    0.23131721,    0.67617702, \
      -0.36140713,   -0.70176214,    0.61393386, \
       0.00000000,    0.00000000, -129.64262390, \
      46.20292282,   54.15955353,  119.48999023, \
      79.64262390,  179.64262390,   20.00000000 )
scene hairpin, store
png build/gallery/nova-rna/hairpin.png, width=2400, height=1800, dpi=600, ray=1

# Retain the two inner UCAC nucleotides and one supporting beta strand.
set_view ( \
      -0.51542813,    0.85233271,    0.08867233, \
       0.27151933,    0.26058167,   -0.92648494, \
      -0.81277984,   -0.45346013,   -0.36573589, \
       0.00000000,    0.00000000,  -61.03426361, \
      43.16179657,   50.48563004,  121.46535492, \
      37.16119003,   84.90733337,   20.00000000 )
scene recognition_context, store
hide cartoon, kh3 or hairpin
show cartoon, support
show sticks, inner_bases or recognition_atoms
enable recognition_links
scene recognition, store
png build/gallery/nova-rna/recognition.png, width=2400, height=1800, dpi=600, ray=1

# Look down on the G3-C18 pair. Keep both riboses and phosphates.
scene hairpin, recall, animate=0
set_view ( \
      -0.88750196,    0.33439198,    0.31705257, \
       0.39528382,    0.90608817,    0.15084735, \
      -0.23683544,    0.25920308,   -0.93633473, \
       0.00000000,    0.00000000,  -45.62850571, \
      51.70832825,   64.35377502,  115.00550842, \
      15.62850380,   75.62850189,   20.00000000 )
scene stem_context, store
hide cartoon, kh3 or hairpin
show sticks, gc_pair
enable base_links
scene pair, store
png build/gallery/nova-rna/pair.png, width=2400, height=1800, dpi=600, ray=1

# Isolate the two bases and their C1' attachments for interactive inspection.
hide sticks, gc_pair
show sticks, gc_pair and name N1+C2+N2+N3+C4+C5+C6+O6+N7+C8+N9+N4+O2+C1'
set_view ( \
      -0.94447237,   -0.28242594,    0.16795090, \
       0.20510687,   -0.90603745,   -0.37017196, \
       0.25671598,   -0.31516933,    0.91365486, \
       0.00000000,    0.00000000,  -27.31445885, \
      52.49968338,   64.36468506,  114.94091034, \
      13.31445789,   41.31445694,   20.00000000 )
scene bases, store
scene hairpin, recall, animate=0
save build/gallery/nova-rna/view.pse
