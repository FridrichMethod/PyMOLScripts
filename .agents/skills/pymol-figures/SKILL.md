---
name: pymol-figures
description: Create, revise, or review PyMOL structure figures, replayable PML scripts, and interactive PSE sessions. Use for publication renders, matched molecular views, and cutaways that preserve the user's .pymolrc style.
---

# PyMOL figures

Identify what the reader should see and the final panel dimensions. For a
review, report issues by view and distinguish checks you ran from those
that need missing inputs or images.

## Preserve the style and the inputs

Keep a replayable `.pml` with the study for every view. One script can
produce several panels. Run it from the project root in a fresh process.
For example, with the script and its output directory in `figures/`, run

```sh
test -r "$HOME/.pymolrc" &&
  pymol -kcqy -d "@$HOME/.pymolrc" figures/overview.pml
```

`-k` skips automatic startup files and plugins. Load the original
`~/.pymolrc` explicitly as above. If it is unavailable, report the missing
file and leave the render unverified. Do not edit it, call `reinitialize`,
apply presets, or override lighting, background, color space, ray settings,
representation styling, or label defaults. Adjust selections, visible
representations, pastel colors, camera, and framing.

Load project-relative inputs under explicit object names. Verify chain IDs,
residue numbers, and key atom selections against the source structure and
any construct map. If a CIF lacks bond orders, check ligand connectivity
against the matching atom map and chemical graph. Flag any unresolved
bonds. Keep source files and coordinates intact.

## Compose the comparison

- Show protein context as cartoons and key residues and ligands as sticks.
  Use the project's component palette. Load its PML include if provided
  (e.g., `@scripts/pymol/palette.pml`) or define named pastel colors in
  the script. Color carbons by component and retain element colors on
  heteroatoms, as in `color scaffold, protein_a and elem C`.
- Keep each component's hue consistent across panels and quantitative
  plots. Record shade changes in the PML and distinguish similar colors
  with labels or marks. Keep the parent color on the scaffold. Apply site
  highlights last, following the project's priorities for overlapping
  roles. For example, an enzyme study may give acceptor and catalytic
  residues priority over redesign status.
- Compare several angles. For matched panels, use the same reference frame,
  orientation, and scale. Keep an existing common frame or record the fit
  selections and alignment steps in the PML. Set the viewport to the final
  aspect ratio and paste the chosen `get_view` output into the script as
  `set_view`.
- Give each panel unique scene names. For a cutaway, store the full scene
  first (`scene a_full, store`). Hide only the obstructing representation,
  disclose exactly what was hidden, and store the cutaway with the same
  camera (`scene a_cutaway, store`).

## Export and verify

Ray trace at **600 dpi**. Multiply each final dimension in inches by 600
to get pixels. For a 5 by 3.75 inch panel, use a 4:3 viewport and finish
the PML after `set_view` with

```pml
scene overview, store
png figures/overview.png, width=3000, height=2250, dpi=600, ray=1
save figures/overview.pse
```

1. Replay from a clean process. Reopen the script-generated `.pse` and
   verify the named selections, camera, and stored scenes.
2. Verify pixel dimensions and resolution. Open **every** saved PNG at its
   intended size and inspect details at full resolution. Check for occlusion,
   overlap, clipping, poor contrast, and illegible labels. Fix the PML,
   render again, and recheck the result.
3. Supply the PML, inputs or resolvable paths, requested PNGs and interactive
   session, replay command, PyMOL version (`cmd.get_version()[0]`), and style
   file SHA-256 (`sha256sum "$HOME/.pymolrc"` or `shasum -a 256 "$HOME/.pymolrc"`).
