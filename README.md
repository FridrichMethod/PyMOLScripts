# PyMOLScripts

Recreate pastel molecular figures in PyMOL. Each script saves transparent 600 dpi PNGs and an interactive session.

[Install](#usage) &middot; [Try a figure](#try-a-figure) &middot; [Render all](#render-the-gallery) &middot; [Codex skill](#pymol-figure-skill)

## Gallery

<p align="center">
  <a href="scripts/gallery/kras-raf/"><img src="assets/gallery/kras-raf/cover.png" width="560" alt="Gray KRAS at a blue RAF1 interface with a lavender zinc-binding domain below"><br><b>Where KRAS meets RAF1</b></a> &middot; 6XHB<br>
  <a href="scripts/gallery/kras-raf/view.pml">View script</a> &middot; <a href="#try-a-figure">Run this example</a>
</p>

<table>
  <tr>
    <td align="center" width="50%">
      <a href="scripts/gallery/zinc-fingers/"><img src="assets/gallery/zinc-fingers/cover.png" width="425" alt="Three gold zinc ions in lavender fingers around a teal DNA duplex"><br><b>Zinc fingers</b></a><br>
      <sub>1AAY &middot; Zif268 and DNA</sub>
    </td>
    <td align="center" width="50%">
      <a href="scripts/gallery/bira/"><img src="assets/gallery/bira/cover.png" width="425" alt="The gold ligand between the two surface lobes of BirA"><br><b>Pocket cutaway</b></a><br>
      <sub>2EWN &middot; BirA</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <a href="scripts/gallery/nucleosome/"><img src="assets/gallery/nucleosome/cover.png" width="425" alt="Peach and coral DNA surfaces around eight pastel histone cartoons"><br><b>DNA wrapping</b></a><br>
      <sub>1KX5 &middot; Nucleosome</sub>
    </td>
    <td align="center" width="50%">
      <a href="scripts/gallery/nova-rna/"><img src="assets/gallery/nova-rna/cover.png" width="425" alt="Violet and blue KH3 beside a teal and peach RNA hairpin"><br><b>RNA hairpin</b></a><br>
      <sub>1EC6 &middot; NOVA-2 KH3</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <a href="scripts/gallery/lpla/"><img src="assets/gallery/lpla/cover.png" width="425" alt="Blue electron density around a teal lipoyl-AMP molecule"><br><b>Ligand density</b></a><br>
      <sub>3A7R &middot; Lipoyl-AMP</sub>
    </td>
    <td align="center" width="50%">
      <a href="scripts/gallery/psph/"><img src="assets/gallery/psph/cover.png" width="425" alt="Pastel gradient along phosphoserine phosphatase from the N to the C terminus"><br><b>Trace a fold</b></a><br>
      <sub>6HYJ &middot; Human PSPH</sub>
    </td>
  </tr>
</table>

## Try a figure

Select any image for the full-size figures, script and a suggested edit.
To recreate the featured complex, run this command from the repository root
with PyMOL on your path. It leaves your startup files untouched.

```sh
pymol -kcqy -d "@configs/.pymolrc" scripts/gallery/kras-raf/view.pml
```

Open `build/gallery/kras-raf/view.pse` in PyMOL. Switch from `interface` to
`strands` to hide the blue surface without moving the camera. Select
`contacts` to see three distances between the two chains.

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

## Render the gallery

Run any guide's PML from the repository root. The command starts a fresh
process with [the shared settings](configs/.pymolrc), skipping personal
startup files and the Python hook. The first run downloads coordinates
and, for [LplA](scripts/gallery/lpla/), the PDBe electron density map.
PyMOL caches them in `build/gallery/inputs/`. Each run replaces its own PNG
and PSE files in `build/gallery/<topic>/`. The original images are 2400 x
1800 pixels (4 x 3 inches at 600 dpi).

Only the [BirA electrostatics](scripts/gallery/bira/) need APBS and PDB2PQR.
To reproduce every panel on Linux, use Bash, curl and awk with the following
conda environment.

```sh
conda create -n pymol-gallery -c conda-forge pymol-open-source apbs 'pdb2pqr>=3,<4' pillow numpy
conda activate pymol-gallery
python scripts/gallery/render.py
```

The [renderer](scripts/gallery/render.py) follows the [gallery index](scripts/gallery/index.json).
It checks fresh exports, [reopens the sessions](tests/check_gallery.py),
compares matched cameras and creates small covers from the large images.
The [render workflow](.github/workflows/render-gallery.yml) makes the
images and sessions available as a downloadable artifact.

Review each PNG at full resolution and each cover on light and dark
backgrounds. Check for clipping, unexpected shading, occlusion and hidden
contact endpoints. After review, copy only the approved PNGs, including
`cover.png`, to the matching directory in [assets/gallery](assets/gallery/).
