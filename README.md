# PyMOLScripts

PyMOL startup files and [five pairs of molecular views](#demos).

## Usage

Install `configs/.pymolrc` and `configs/.pymolrc.py` into your home directory, where PyMOL loads them automatically.

Linux and macOS:

```sh
curl -fsSL https://raw.githubusercontent.com/FridrichMethod/PyMOLScripts/main/install.sh | sh
```

Windows (PowerShell 7):

```powershell
$f = Join-Path ([IO.Path]::GetTempPath()) "PyMOLScripts-install-$PID.ps1"; Invoke-WebRequest -UseBasicParsing -ErrorAction Stop -OutFile $f https://raw.githubusercontent.com/FridrichMethod/PyMOLScripts/main/install.ps1; pwsh -NoProfile -ExecutionPolicy Bypass -File $f; Remove-Item $f
```

The installer writes two files, `~/.pymolrc` and `~/.pymolrc.py` (`%USERPROFILE%\.pymolrc` and `%USERPROFILE%\.pymolrc.py` on Windows), and keeps a copy of what it wrote, the record, under `${XDG_STATE_HOME:-~/.local/state}/pymolscripts/` (`%LOCALAPPDATA%\pymolscripts\` on Windows). Rerun the same command to update: files that are already current are left untouched, changed files are replaced atomically, and a symlink whose content changes is replaced by a regular file instead of being written through. Nothing is changed unless both files were fetched, and a deleted file is simply installed again.

From a clone (a git checkout of your own), `./install.sh` (or `pwsh -File install.ps1`) installs the clone's own copies instead of downloading them. A copy of the installer under another name, or next to a `.git` and `configs/` that are not yours (owned by another user, or symlinks), always downloads, so files someone else placed next to it in a shared directory such as `/tmp` are never installed. Options: `--prefix DIR` (`-Prefix DIR`) installs into another absolute directory, `--force` (`-Force`) overwrites local edits (see below), and `PYMOLSCRIPTS_REF` selects the branch, tag or commit to download (default `main`). Exit status is 0 on success, including when everything is already current, 1 on error, 2 on a usage error and 3 when a local edit stopped the run.

### Local edits

You may view and edit these rc files in `PyMOL -> File -> Edit pymolrc`. Before writing anything, the installer compares each file with its record and with the new upstream copy, ignoring line endings (that editor saves the CRLF files with LF). A file that matches neither was edited locally: the installer then changes nothing at all, prints the file, how to see the edit and the command that overwrites it, and exits with status 3. To keep an edit, either

- commit it to `configs/` here; once an update carries it, the next run finds the file current, or
- move host-only settings to `~/.pymolrc.local.pml`, which PyMOL runs after `.pymolrc.py` and `.pymolrc` and the installer never touches.

To overwrite the edit instead, rerun with `--force`, for example

```sh
curl -fsSL https://raw.githubusercontent.com/FridrichMethod/PyMOLScripts/main/install.sh | sh -s -- --force
```

or, on Windows, the PowerShell line above with `-File $f -Force`. The command the stopped run prints is this one with its `--prefix`, `PYMOLSCRIPTS_REF` and `PYMOLSCRIPTS_BASE_URL` added; it always runs the installer from `main`, since older ones have no `--force`, and downloads only the configs from `PYMOLSCRIPTS_REF`. Each edited file is first copied to `~/.pymolrc.local-YYYYmmddHHMMSS` (or `~/.pymolrc.py.local-...`, with `-N` added when the name is taken), a name PyMOL never runs. An edited symlink is replaced without a copy, and its target is left untouched.

Files installed before the record existed have none. The first run records them without stopping when they match the new upstream copy, or update them when they match the configs at commit `41785ca`, which is all that earlier installs wrote; any other unrecorded file counts as a local edit.

## PyMOL figure skill

Use [`$pymol-figures`](.agents/skills/pymol-figures/SKILL.md) in Codex to
create or review structure figures with your existing `~/.pymolrc`. For example,

> Use $pymol-figures to show both complexes at the same scale. Save the
> PML, an interactive session, and two 600 dpi panels for a paper.

To use the skill in another project, copy the
[`pymol-figures` directory](.agents/skills/pymol-figures) into that project's
`.agents/skills/`. The installers above manage only the PyMOL startup files.

## Demos

Each [gallery script](scripts/demos) generates two transparent PNGs and a
PyMOL session. [Replay the gallery](#replay-the-gallery) to switch between
the published views and their full structural context.

### Cartoon | From fold to sheet

Follow chain A of human phosphoserine phosphatase from violet at the
N terminus to pink at the C terminus. The second view isolates the six
central beta strands in their original positions. Phosphoserine (SEP 301,
occupancy 0.46) changes from spheres to sticks beside the green calcium ion.

<p align="center">
  <img src="assets/demo_cartoon.png" width="49%" alt="Human phosphoserine phosphatase colored from violet to pink along chain A">
  <img src="assets/demo_cartoon_detail.png" width="49%" alt="Six central beta strands with phosphoserine in sticks and calcium in green">
</p>

[PDB 6HYJ](https://www.rcsb.org/structure/6HYJ) &middot; [Replay the views](scripts/demos/cartoon.pml)

### Sticks | Lipoyl-AMP and its electron density

From top to bottom, the dashes connect lipoyl-AMP to Asn121, Thr151, and
Asn83 of E. coli LplA chain A. The corresponding heavy-atom distances are
3.09, 2.76, and 3.12 angstroms. The closer view keeps the same orientation
and shows the [PDBe 2Fo-Fc map](https://www.ebi.ac.uk/pdbe/coordinates/files/3a7r.ccp4)
at 1 sigma within 1.6 angstroms of the ligand.

<p align="center">
  <img src="assets/demo_sticks.png" width="49%" alt="Lipoyl-AMP in teal and three LplA side chains in peach, with dashed distances">
  <img src="assets/demo_sticks_detail.png" width="49%" alt="Blue experimental electron density mesh around the same lipoyl-AMP molecule">
</p>

[PDB 3A7R](https://www.rcsb.org/structure/3A7R) &middot; [Replay the views](scripts/demos/sticks.pml)

### Surface | Opening the BirA pocket

On the left, blue, mint, and peach mark residues 3-61, 62-270, and 271-320
of BirA chain A. On the right, the center switches to cartoon. Hiding
residues 113-125 (pink) and 213-222 (violet) reveals the corepressor
analog BTX, shown as spheres with gold carbons.

<p align="center">
  <img src="assets/demo_surface.png" width="49%" alt="BirA surface with blue and peach ends, a mint center and two highlighted loops">
  <img src="assets/demo_surface_detail.png" width="49%" alt="The middle of BirA in cartoon with a gold-carbon BTX molecule between the surface lobes">
</p>

[PDB 2EWN](https://www.rcsb.org/structure/2EWN) &middot; [Replay the views](scripts/demos/surface.pml)

### APBS | Electrostatic potential on the same surface

Both views use the cameras above. **Red, white, and blue correspond to
-5, 0, and +5 kT/e** on the surface. The cutaway keeps the central surface
and shows the two ends as cartoons. The same two loops are hidden.

APBS modeled chain A alone at 0.150 M ionic strength. PDB2PQR filled in
five missing heavy atoms of Glu320 for the calculation. The displayed
surface uses the deposited heavy atoms. BTX is shown only for orientation.

<p align="center">
  <img src="assets/demo_apbs.png" width="49%" alt="Red, white and blue electrostatic potential on the complete BirA chain A surface">
  <img src="assets/demo_apbs_detail.png" width="49%" alt="Potential on the central surface with terminal cartoons and BTX as a positional reference">
</p>

[PDB 2EWN](https://www.rcsb.org/structure/2EWN) &middot; [Replay the views](scripts/demos/apbs.pml)

### Nucleic acids | A hairpin and a single base pair

The NOVA-2 KH3 domain (chain A) holds a 20-nucleotide RNA hairpin (chain D).
Teal marks nucleotides 1-10 and peach marks 11-20. The second view isolates
G3 and C18. Dashes trace the three base-pair contacts listed in 1EC6.

<p align="center">
  <img src="assets/demo_na.png" width="49%" alt="Violet and blue KH3 domain beside a teal and peach RNA hairpin">
  <img src="assets/demo_na_detail.png" width="49%" alt="Guanine 3 and cytosine 18 from RNA chain D with three dashed base-pair contacts">
</p>

[PDB 1EC6](https://www.rcsb.org/structure/1EC6) &middot; [Replay the views](scripts/demos/na.pml)

## Replay the gallery

Run from the repository root with PyMOL on `PATH`. For a single pair,
choose a script from the gallery. For example, to rebuild the cartoon
views and open them later in `build/demos/cartoon.pse`, run

```sh
test -r "$HOME/.pymolrc" &&
  pymol -kcqy -d "@$HOME/.pymolrc" scripts/demos/cartoon.pml
```

The first run fetches mmCIF coordinates and, for the sticks demo, a PDBe
electron density map. PyMOL caches these inputs beside the sessions in
`build/demos/`. The scripts replace their own outputs in `assets/` and
`build/demos/`. Each ray-traced panel is 4 by 3 inches at 600 dpi.

To rebuild all five pairs on Linux, install APBS, PDB2PQR 3.x, and curl.
The [APBS preparation script](scripts/apbs/prepare_apbs.sh) uses Bash 4+
and GNU sed. The final check needs NumPy and Pillow in PyMOL's Python.

```bash
(
  set -e
  sha256sum "$HOME/.pymolrc"
  bash scripts/apbs/prepare_apbs.sh 2ewn A
  for pml in scripts/demos/*.pml; do
    pymol -kcqy -d "@$HOME/.pymolrc" "$pml"
  done
  pymol -kcqy -d "@$HOME/.pymolrc" tests/check_demos.py
)
```

The check prints the PyMOL version, inspects both PNGs per demo, reopens
the sessions, and compares the BirA cameras. Inspect the PNGs at print size
and full resolution before using them.
