# PyMOLScripts

A collection of PyMOL settings for molecular visualization and rendering.

[Install or update](#install-or-update) &middot; [Startup extras](#startup-extras) &middot; [Local edits](#local-edits) &middot; [Gallery](#gallery) &middot; [Agent skill](#pymol-figure-skill)

## Usage

Install the two startup files to use these defaults whenever you open PyMOL.

| File | What it does |
| --- | --- |
| [`.pymolrc`](configs/.pymolrc) | Sets the appearance of cartoons, sticks, surfaces and labels, along with lighting, antialiasing and ray tracing. |
| [`.pymolrc.py`](configs/.pymolrc.py) | Loads ColorBrewer palettes and makes the PyMOL script repository available to Python. See [startup extras](#startup-extras) for network and offline options. |

To preview the settings without changing your startup files, [try a gallery example](#try-a-figure).

### Install or update

**From your own Git checkout**, run `./install.sh` on Linux or macOS, or
`pwsh -NoProfile -File .\install.ps1` on Windows. To pin the installer
and configs to the same release, clone its tag first. Replace `TAG` with
a release tag that includes the installers (v0.2.0 or later).

```sh
gh repo clone FridrichMethod/PyMOLScripts -- --branch TAG --depth 1
cd PyMOLScripts
```

**Without a checkout**, these commands download the installer and settings
from `main`. Rerun the same command to update.

**Linux and macOS**

```sh
(
  installer=$(curl -fsSL https://raw.githubusercontent.com/FridrichMethod/PyMOLScripts/main/install.sh) &&
  [ -n "$installer" ] &&
  printf '%s\n' "$installer" | sh -s
)
```

**Windows with PowerShell 7**

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $f = Join-Path ([IO.Path]::GetTempPath()) ([IO.Path]::GetRandomFileName() + '.ps1')
    [IO.File]::Open($f, 'CreateNew').Dispose()
    try {
        Invoke-WebRequest -UseBasicParsing -OutFile $f 'https://raw.githubusercontent.com/FridrichMethod/PyMOLScripts/main/install.ps1'
        if ((Get-Item -LiteralPath $f).Length -eq 0) { throw 'Empty installer' }
        pwsh -NoProfile -ExecutionPolicy Bypass -File $f
        if ($LASTEXITCODE -ne 0) { throw "Installer exited with code $LASTEXITCODE" }
    } finally {
        [IO.File]::Delete($f)
    }
}
```

**Source ZIP users** should set `PYMOLSCRIPTS_REF` to the archive's tag
before running the bundled installer. An archive has no `.git`, so the
installer downloads the configs and defaults to `main`. In download mode
`PYMOLSCRIPTS_REF` selects the installed files only. The commands above fetch
the installer itself from `main`. You can also use these commands with
`PYMOLSCRIPTS_REF` set to `v0.1.0` or `v0.1.1` to retrieve the original
configs from those tags, which predate the installers.

The installers trust local files only when run under their original name
next to your own `.git`, `configs/` and both config files, with no symlinks
among them. Otherwise they download both files. Use `--prefix DIR` or
`-Prefix DIR` to install into another absolute directory.

These commands install only the two startup files. Add `--client` or
`-Client` to install the [agent skill](#pymol-figure-skill) with them. The
skill files in `skills/` must then meet the same conditions as `configs/`,
or the installers download everything.

### Startup extras

PyMOL loads `~/.pymolrc.py` and `~/.pymolrc` on startup. On Windows, the
home directory is `%USERPROFILE%`. By default, the Python hook uses Git to
clone [Pymol-script-repo](https://github.com/Pymol-Scripts/Pymol-script-repo)
into `~/Pymol-script-repo` and downloads [ColorBrewer palettes](https://gist.github.com/frankrowe/9007567).
It checks for updates weekly. Only a verified checkout on the default
`master` branch with no local changes can fast-forward automatically.
The style still loads if Git, the network or the cache is unavailable.

Set `PYMOLSCRIPTS_OFFLINE=1` in the environment before launching PyMOL
to skip both network operations. The hook can still load cached palettes
and uses local Git to verify the script repository before adding it to
Python's import path. Gallery scripts fetch their own inputs.

### Local edits

The installer keeps a record of each installed file under
`${XDG_STATE_HOME:-$HOME/.local/state}/pymolscripts/` on Linux and macOS,
or `%LOCALAPPDATA%\pymolscripts\` on Windows. An update checks every file
before writing, ignores CRLF versus LF for edit detection, leaves identical
files alone and restores missing files. It replaces changed files one at a
time by rename, once every new file is written beside the old one, so a
directory it cannot write to stops it with nothing replaced. Replacing a
symlink leaves its target untouched.

If you copied both files from v0.1.0 or v0.1.1, rerun the current installer.
It recognizes an intact pair of regular files without records. The shell
installer uses `sha256sum` or `shasum` for this check. Downloads also recognize
individual files written by the earlier installer before it kept records.

If an edit would be overwritten, the installer stops before changing any
file. Inspect the diff it suggests or open **File > Edit pymolrc** in PyMOL.
Keep host-specific PyMOL commands in `~/.pymolrc.local.pml`, which runs
after both files. The installer leaves it alone.

The same checks cover the skill files when you select a client, so an edited
`SKILL.md` also stops the update of the startup files. To keep your own
version, move it to a skill with another name. The installer also stops,
even with `--force` or `-Force`, if a directory that leads to a skill file,
such as `~/.claude`, is a symlink or junction. It never writes through one.

To replace edits, review the printed command before running it. With
`--force` or `-Force`, the installer backs up each edited regular file as
`<name>.local-YYYYmmddHHMMSS` with a numeric suffix if needed. An edited
symlink is replaced without a backup. The printed download command uses
the installer from `main` and preserves the ref, base URL, prefix and client.

The installer scripts return `0` on success, `1` on error, `2` for invalid
arguments and `3` for a local edit or a linked client directory. The
PowerShell download example throws on failure and includes the installer's
exit code in the error.

### Restore or uninstall

Close PyMOL. Save any local edits, then move the two installed files out
of the startup directory. To restore a backup, copy the desired
`<name>.local-...` file back to its original name. Remove only the matching
pair of record files under `pymolscripts/installed/` if you want to
forget that installation. To remove the skill, move the `pymol-figures`
directories out of `~/.agents/skills/` and `~/.claude/skills/`. Their records
are under `.agents/` and `.claude/` beside that pair. Keep any personal files
in `~/Pymol-script-repo`. The hook's disposable cache files are
`pymolscripts/colorbrewer.json` and `.pymol_script_repo_last_update` under
`$XDG_CACHE_HOME` or `~/.cache`.

## Gallery

These examples show the same [PyMOL settings](configs/.pymolrc) applied to
different structures. Each example uses its own colors, selections and camera.

[Try a figure](#try-a-figure) &middot; [Download sessions](https://github.com/FridrichMethod/PyMOLScripts/releases) &middot; [Render all](#render-the-gallery)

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

### Try a figure

Select any image for the full-size figures, script and a suggested edit.
To explore the scenes without rendering, download the gallery ZIP from
[Releases](https://github.com/FridrichMethod/PyMOLScripts/releases),
extract it and open `kras-raf/view.pse` in PyMOL.

To recreate the featured complex, run this command from the repository root
with PyMOL on your path. It leaves your startup files untouched.

```sh
pymol -kcqy -d "@configs/.pymolrc" scripts/gallery/kras-raf/view.pml
```

Open `build/gallery/kras-raf/view.pse` in PyMOL. Switch from `interface` to
`strands` to hide the blue surface without moving the camera. Select
`contacts` to see three distances between the two chains.

### Render the gallery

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
compares matched cameras, checks the visible contacts against the atom pairs
and distances in the guides, and creates small covers from the large images.
The [render workflow](.github/workflows/render-gallery.yml) makes the
images and sessions available as a downloadable artifact.

Review each PNG at full resolution and each cover on light and dark
backgrounds. Check for clipping, unexpected shading, occlusion and hidden
contact endpoints. After review, copy only the approved PNGs, including
`cover.png`, to the matching directory in [assets/gallery](assets/gallery/).

## PyMOL figure skill

Use the [`pymol-figures` skill](skills/pymol-figures/SKILL.md) in Codex or
Claude Code to create or review structure figures with your existing
`~/.pymolrc`. Invoke it as `$pymol-figures` in Codex or `/pymol-figures` in
Claude Code. For example,

> Use $pymol-figures to show both complexes at the same scale. Save the
> PML, an interactive session, and two 600 dpi panels for a paper.

The [installers](#install-or-update) put the skill in your home directory,
together with the startup files, when you name a client.

| Linux and macOS | Windows | Installs |
| --- | --- | --- |
| `--client codex` | `-Client codex` | `~/.agents/skills/pymol-figures/` |
| `--client claude` | `-Client claude` | `~/.claude/skills/pymol-figures/` |
| `--client all` | `-Client all` | both |

From a checkout, run `./install.sh --client all` or
`pwsh -NoProfile -File .\install.ps1 -Client all`. In the download commands,
replace `sh -s` with `sh -s -- --client all`, or add `-Client all` after
`-File $f`. Rerun with the same client to update the skill. The selected ref
must contain [`skills/pymol-figures/`](skills/pymol-figures/). Releases up to
v0.2.0 do not, and the installer then stops without changing anything.

On a host that uses the owner's dotfiles, `dotfiles sync pymol` installs and
updates the startup files and the skill for both clients.

## Releases

The [release workflow](.github/workflows/release.yml) runs when a new
stable tag such as `v1.2.3` is pushed. It runs the three-platform tests,
ShellCheck and a fresh gallery render at the tagged commit. After these
checks pass, it verifies the archive contents and SHA-256, checks the tag
again and publishes the gallery ZIP and its checksum on GitHub Releases.
Branch pushes and prerelease tags do not publish releases.

Maintainers can add notes in `.github/releases/<tag>.md` before tagging.
The workflow prepends them to GitHub's generated notes. A retry leaves
an existing release untouched and stops for review if it finds a draft
or missing assets.
