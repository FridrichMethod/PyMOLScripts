# Install the PyMOL startup files configs/.pymolrc and configs/.pymolrc.py as
# DIR\.pymolrc and DIR\.pymolrc.py, where DIR is -Prefix or %USERPROFILE%
# ($HOME on Linux and macOS). With -Client, also install the agent skill
# skills/pymol-figures for that client:
#   codex   DIR\.codex\skills\pymol-figures\SKILL.md and agents\openai.yaml
#   claude  DIR\.claude\skills\pymol-figures\SKILL.md
#   all     both
# Without it, nothing is created or changed in DIR\.codex and DIR\.claude.
# Native Windows counterpart of install.sh; runs on PowerShell 7 (pwsh) and
# Windows PowerShell 5.1.
#
#   pwsh -NoProfile -File install.ps1 [-Prefix DIR] [-Client codex|claude|all] [-Force]
#
# Source: the configs\ directory next to this script (with -Client, skills\
# too) when the script is named install.ps1, sits in a git checkout (.git next
# to it) that holds every selected file, and .git, those files and the
# directories that lead to them belong to the user running it (on Windows:
# owned by that user, or by the owner that user's new files get) and are not
# links; otherwise every file is downloaded with Invoke-WebRequest from
#   $env:PYMOLSCRIPTS_BASE_URL (default https://raw.githubusercontent.com/FridrichMethod/PyMOLScripts)
#   /$env:PYMOLSCRIPTS_REF (default main)/configs/<name>
# or, for the skill, .../skills/pymol-figures/<name>.
# A copy run from a shared directory such as C:\Temp or /tmp therefore never
# installs a .git and configs\ that someone else put next to it, whatever its
# name.
#
# The same command installs and updates. After writing a file it keeps a copy
# of the bytes it wrote, the record, at
#   %LOCALAPPDATA%\pymolscripts\installed\<drive>\<path of DIR>\<name>
# on Windows (LOCALAPPDATA, else the Local AppData known folder) and, like
# install.sh, at ${XDG_STATE_HOME:-$HOME/.local/state}/pymolscripts/installed<DIR>/<name>
# elsewhere, in a directory created private. Before writing anything it
# classifies every selected file, treating CRLF and LF as equal because
# PyMOL's File > Edit pymolrc saves the CRLF configs with LF on Linux and macOS:
#   - absent, or a dangling symlink: installed;
#   - byte-identical to the new upstream: left alone, and only recorded;
#   - otherwise equal to the new upstream or record, part of a recognized
#     unrecorded pair, or unrecorded and equal to the downloaded legacy
#     config: updated;
#   - anything else is a local edit: nothing at all is written, a message on
#     stderr says how to keep or overwrite the edit, and the exit status is 3.
# -Force overwrites local edits after copying each edited regular file to
# DIR\<name>.local-yyyyMMddHHmmss (plus -N when taken), a name PyMOL never
# runs; an edited symlink is replaced and its target left untouched.
# Host-only settings belong in DIR\.pymolrc.local.pml, which PyMOL runs after
# both files and this installer never touches.
# A symlink or junction, or anything else that is not a directory, in place of
# a directory between DIR and a skill file is never written through, not even
# with -Force: nothing at all is written and the exit status is 3. Other files
# in the skill directories are left alone.
#
# Each changed file is written to a temporary directory in the directory it
# belongs in and renamed into place, which replaces a symlink instead of
# writing through it, also where DIR\.codex or DIR\.claude is a mount of its
# own. Nothing is renamed until every file was fetched and every new file,
# record and backup is written, so a directory that cannot be written to stops
# the run with nothing replaced. Each file's record is then renamed into place
# right after the file, so a run that stops part way leaves a record that
# matches each file. Only a run stopped (Ctrl+C, a kill or a crash) between a
# file's rename and its record's can separate the two: the next run repairs
# that while upstream is unchanged, and otherwise reports that file as edited.
# PowerShell cleans up after Ctrl+C but not after a kill, which can leave a
# .pymolscripts-install.* directory behind.
#
# Exit status: 0 success (including "already current"), 1 error, 2 usage
# error, 3 stopped for a local edit or a link to a client directory (nothing
# was changed).
#
# Arguments are parsed from $args rather than a param() block so that an
# unknown or incomplete argument is a usage error (exit 2) instead of being
# ignored or reported by the parameter binder. Only the forms -Prefix DIR and
# -Client NAME are accepted: PowerShell itself splits -Name:value and
# -Name=C:\x tokens.

Set-StrictMode -Version 3.0
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$Prog = 'install.ps1'
$Configs = @('.pymolrc', '.pymolrc.py')
$DefaultBaseUrl = 'https://raw.githubusercontent.com/FridrichMethod/PyMOLScripts'
# A download also recognizes individual files from the pre-record installer.
$LegacyRef = '41785ca151497dce4e613ef9e19f812102a7b564'
$OnWindows = ($PSVersionTable.PSEdition -eq 'Desktop') -or
    ((Get-Variable -Name IsWindows -ValueOnly -ErrorAction Ignore) -eq $true)
$HomeVariable = if ($OnWindows) { 'USERPROFILE' } else { 'HOME' }
$HomeShown = if ($OnWindows) { '%USERPROFILE%' } else { '$HOME' }
$StateShown = if ($OnWindows) { '%LOCALAPPDATA%\pymolscripts' } else { '${XDG_STATE_HOME:-$HOME/.local/state}/pymolscripts' }
$Shell = if ($PSVersionTable.PSEdition -eq 'Desktop') { 'powershell' } else { 'pwsh' }

function Write-Usage {
    @(
        'Usage: install.ps1 [-Prefix DIR] [-Client codex|claude|all] [-Force]'
        ''
        "Install PyMOLScripts' .pymolrc and .pymolrc.py into DIR (default: $HomeShown)"
        'and, with -Client, the pymol-figures skill for Codex, Claude Code or both.'
        'Rerun the same command to update; files that are already current are left'
        'untouched. A copy of what was installed is kept under'
        "$StateShown. A file that differs from"
        'it and from the new upstream is a local edit: the run then writes nothing,'
        'says how to keep or overwrite the edit, and exits 3. An unrecorded pair'
        'from v0.1.0, v0.1.1 or the pre-record installer updates automatically.'
        'Put host-only settings in DIR\.pymolrc.local.pml, which'
        'PyMOL runs after both files and this installer never touches.'
        ''
        'Options:'
        "  -Prefix DIR  absolute directory to install into (default: $HomeShown)"
        '  -Client codex|claude|all'
        '               also install the pymol-figures skill in'
        '               DIR\.codex\skills, DIR\.claude\skills or both'
        '  -Force       overwrite local edits, first copying each edited file to'
        '               DIR\<name>.local-yyyyMMddHHmmss'
        '  -Help        show this help and exit'
        ''
        'Environment:'
        '  PYMOLSCRIPTS_REF       branch, tag or commit to download (default: main)'
        '  PYMOLSCRIPTS_BASE_URL  download base URL'
        "                         (default: $DefaultBaseUrl)"
        ''
        'Exit status: 0 done or already current, 1 error, 2 usage error,'
        '3 stopped for a local edit or a linked client directory (nothing was changed).'
    ) | ForEach-Object { [Console]::Out.WriteLine($_) }
}

function Write-Status([string]$Message) {
    [Console]::Out.WriteLine("PyMOLScripts: $Message")
}

function Exit-Error([string]$Message) {
    [Console]::Error.WriteLine("${Prog}: error: $Message")
    exit 1
}

function Exit-Usage([string]$Message) {
    [Console]::Error.WriteLine("${Prog}: $Message")
    [Console]::Error.WriteLine("Try '$Prog -Help'.")
    exit 2
}

function Test-AbsolutePath([string]$Path) {
    if ($OnWindows) {
        # Drive-qualified (C:\x, C:/x) or UNC (\\server\share, \\?\C:\x).
        return ($Path -match '^[A-Za-z]:[\\/]') -or ($Path -match '^[\\/]{2}[^\\/]')
    }
    return $Path.StartsWith('/')
}

# A symlink or junction, dangling or not.
function Test-Link([string]$Path) {
    $item = Get-Item -LiteralPath $Path -Force -ErrorAction Ignore
    return $null -ne $item -and @('SymbolicLink', 'Junction') -contains [string]$item.LinkType
}

# $Path is no link and belongs to the user running this script: on Windows
# its owner is this user or the owner this user's new files get (the
# Administrators group in an elevated session on Windows Server); elsewhere
# its uid is the one id -u prints. An owner it cannot read is not the user's,
# and the note says why.
$Uid = $null
function Test-Mine([string]$Path) {
    if (Test-Link $Path) { return $false }
    try {
        if ($OnWindows) {
            if ($PSVersionTable.PSEdition -eq 'Desktop') {
                # .NET Framework reads the owner itself. Get-Acl would autoload
                # Microsoft.PowerShell.Security, which fails when PSModulePath
                # lists PowerShell 7's modules first, as it does in a Windows
                # PowerShell started by a program that pwsh started.
                $sections = [Security.AccessControl.AccessControlSections]::Owner
                $acl = if ([IO.Directory]::Exists($Path)) {
                    [IO.Directory]::GetAccessControl($Path, $sections)
                } else {
                    [IO.File]::GetAccessControl($Path, $sections)
                }
            } else {
                $acl = Get-Acl -LiteralPath $Path
            }
            $owner = $acl.GetOwner([Security.Principal.SecurityIdentifier])
            $me = [Security.Principal.WindowsIdentity]::GetCurrent()
            return ($null -ne $owner) -and (($owner -eq $me.User) -or ($owner -eq $me.Owner))
        }
        if ($null -eq $script:Uid) { $script:Uid = ([string](& id -u)).Trim() }
        $owner = [string](Get-Item -LiteralPath $Path -Force).UnixStat.UserId
        return ($script:Uid -ne '') -and ($owner -eq $script:Uid)
    } catch {
        [Console]::Error.WriteLine("${Prog}: note: cannot read the owner of ${Path}: $($_.Exception.Message)")
        return $false
    }
}

# A directory, a link to one, or a directory-type link whose target is gone:
# entries a file rename cannot replace.
function Test-DirectoryEntry([string]$Path) {
    if ([IO.Directory]::Exists($Path)) { return $true }
    $item = Get-Item -LiteralPath $Path -Force -ErrorAction Ignore
    return $null -ne $item -and [bool]($item.Attributes -band [IO.FileAttributes]::Directory)
}

# The first directory between $Dir and $Dir\$Name that is a link, dangling or
# not, or no directory; $null when there is none. Nothing is written through
# it, not even with -Force: what it leads to is kept somewhere else.
function Get-Barrier([string]$Name) {
    $path = $Dir
    $parents = @([IO.Path]::GetDirectoryName($Name) -split '[\\/]' | Where-Object { $_ -ne '' })
    foreach ($part in $parents) {
        $path = [IO.Path]::Combine($path, $part)
        if ((Test-Link $path) -or [IO.File]::Exists($path)) { return $path }
    }
    return $null
}

# The path in the repository, as a URL has it, of the file installed as
# $Dir\$Name: a config, or a skill file without its client's directory.
function Get-Source([string]$Name) {
    if ($Configs -contains $Name) { return "configs/$Name" }
    return ($Name -replace '^[^\\/]+[\\/]', '').Replace('\', '/')
}

# That path below $Root, a checkout or the download directory.
function Get-SourceFile([string]$Root, [string]$Name) {
    return [IO.Path]::Combine([string[]](@($Root) + (Get-Source $Name).Split('/')))
}

# The bytes of $Path, read through links; $null when it is absent or a
# dangling link.
function Read-Bytes([string]$Path) {
    try {
        return , [IO.File]::ReadAllBytes($Path)
    } catch [IO.FileNotFoundException], [IO.DirectoryNotFoundException] {
        return $null
    }
}

function Test-SameBytes([byte[]]$X, [byte[]]$Y) {
    if ($X.Length -ne $Y.Length) { return $false }
    for ($i = 0; $i -lt $X.Length; $i++) {
        if ($X[$i] -ne $Y[$i]) { return $false }
    }
    return $true
}

# Latin-1 maps every byte one-to-one, even in files with invalid UTF-8.
# Replace only CRLF so an isolated CR still counts as a local edit.
function ConvertTo-LfBytes([byte[]]$Bytes) {
    $latin1 = [Text.Encoding]::GetEncoding(28591)
    return ,$latin1.GetBytes($latin1.GetString($Bytes).Replace("`r`n", "`n"))
}

function Test-SameText([byte[]]$X, [byte[]]$Y) {
    return Test-SameBytes (ConvertTo-LfBytes $X) (ConvertTo-LfBytes $Y)
}

# Earlier releases asked users to copy both files by hand. Only recognize
# complete, unrecorded pairs of regular files. Each pair of SHA-256 hashes
# below covers a single file saved with LF (first) or CRLF (second).
function Test-HistoricalPair([hashtable]$Files) {
    foreach ($name in $Configs) {
        $file = $Files[$name]
        if ($file.Link -or $null -eq $file.Found -or $null -ne $file.Recorded) { return $false }
    }
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $rc = [BitConverter]::ToString($sha.ComputeHash($Files['.pymolrc'].Found)).Replace('-', '')
        $py = [BitConverter]::ToString($sha.ComputeHash($Files['.pymolrc.py'].Found)).Replace('-', '')
    } finally {
        $sha.Dispose()
    }
    # v0.1.0
    if ($rc -in @(
        'eff6e151859acce817b23f32441e1dd6684f330d6c509e99434e8e07e0ffee26'
        '68344d55530d00f0642b5cdb102a15ab9f66ebe69afaa7faf2f7a08c25dd2943'
    )) {
        return $py -in @(
            'f9b4d970c58c121366dfcf6bd0fe9c4638d4a514aaf1b9a62ed2d95327d8788d'
            '0d897158756f4bef85becf07eb595da0dc748d3f2bb223d8aeb815ef9a0dcab0'
        )
    }
    # v0.1.1 and $LegacyRef share .pymolrc.py.
    return ($rc -in @(
        '58eaefba35b3d0bbd3c669389b87789a36019d928f06dfc5cfda37ec90b791b8'
        '9e9660dd58ecfe67f58d43d2147ca3f49d9f4c74a07e24806c8a9bd61d13f308'
        'fb8f611d5087acef29068b24578f49703bdfcd55f53826ea28efa8b997575b3d'
        '1e957e1bd98859609d6ad401e49ed2fcf0357d22434da877f9e9d05bff7acfe8'
    )) -and ($py -in @(
        'f3e2f75c22d1b49f421cad66f0bdff65424ecb9d9b9a7400503a4479e8f509cc'
        '3c303587a195c19ca3a91ab096e81911d383d537d4599373b00fbafb77d6a81f'
    ))
}

# Rename $From over $To. The overwrite overload of File.Move (.NET Core 3.0+,
# so PowerShell 7) renames over the destination entry itself, replacing a
# symlink instead of following it. Windows PowerShell 5.1 lacks it: there a
# regular file is swapped with File.Replace, and a link is deleted first
# (File.Delete removes the link, not its target).
function Move-Replace([string]$From, [string]$To) {
    $overwriteMove = [IO.File].GetMethod('Move', [Type[]]@([string], [string], [bool]))
    if ($null -ne $overwriteMove) {
        [IO.File]::Move($From, $To, $true)
    } elseif ([IO.File]::Exists($To) -and -not (Test-Link $To)) {
        # [NullString]::Value: PowerShell would pass $null as "" (an invalid path).
        [IO.File]::Replace($From, $To, [NullString]::Value)
    } else {
        [IO.File]::Delete($To)
        [IO.File]::Move($From, $To)
    }
}

function Get-Message($ErrorRecord) {
    return ($ErrorRecord.Exception.Message -replace '\s+', ' ').Trim().TrimEnd('.')
}

# $Word as a PowerShell single-quoted string. PowerShell ends one at U+2018,
# U+2019, U+201A and U+201B as well as at U+0027, and the escaping function
# of PowerShell's own code generation doubles each of them.
function ConvertTo-Quoted([string]$Word) {
    return "'" + [Management.Automation.Language.CodeGeneration]::EscapeSingleQuotedStringContent($Word) + "'"
}

# Where the records of what was installed into $Dir live.
function Get-RecordDir([string]$Dir) {
    if (-not $OnWindows) {
        $base = $env:XDG_STATE_HOME
        if ([string]::IsNullOrEmpty($base) -or -not $base.StartsWith('/')) {
            $homeDir = $env:HOME
            if ([string]::IsNullOrEmpty($homeDir) -or -not $homeDir.StartsWith('/')) {
                Exit-Error 'cannot locate the record directory; set XDG_STATE_HOME or HOME to an absolute path'
            }
            $base = "$homeDir/.local/state"
        }
        return $base.TrimEnd('/') + '/pymolscripts/installed' + $Dir.TrimEnd('/')
    }
    $base = $env:LOCALAPPDATA
    if ([string]::IsNullOrEmpty($base) -or -not (Test-AbsolutePath $base)) {
        $base = [Environment]::GetFolderPath('LocalApplicationData')
    }
    if ([string]::IsNullOrEmpty($base)) {
        Exit-Error 'cannot locate the record directory; set LOCALAPPDATA'
    }
    # C:\x -> C\x, \\server\share\x -> UNC\server\share\x, \\?\C:\x -> C\x.
    $path = $Dir -replace '^[\\/]{2}[?.][\\/]', ''
    if ($path -match '^([A-Za-z]):(.*)$') {
        $path = $Matches[1] + '\' + $Matches[2]
    } elseif ($path -match '^[\\/]{2}(.*)$') {
        $path = 'UNC\' + $Matches[1]
    }
    $parts = @($path -split '[\\/]+' | Where-Object { $_ -ne '' })
    return [IO.Path]::Combine([string[]](@($base, 'pymolscripts', 'installed') + $parts))
}

# Create $Path and any missing parent, each readable only by its owner.
function New-PrivateDirectory([string]$Path) {
    $missing = @()
    $p = $Path
    while ($p -and -not [IO.Directory]::Exists($p)) {
        $missing = @($p) + $missing
        $p = [IO.Path]::GetDirectoryName($p)
    }
    $modeType = 'System.IO.UnixFileMode' -as [type]
    foreach ($d in $missing) {
        [void][IO.Directory]::CreateDirectory($d)
        if ($OnWindows) { continue } # %LOCALAPPDATA% is private already
        if ($null -ne $modeType) {
            [IO.File]::SetUnixFileMode($d, [Enum]::Parse($modeType, 'UserRead, UserWrite, UserExecute'))
        } else {
            & chmod 700 -- $d
            if ($LASTEXITCODE -ne 0) { throw "chmod 700 $d failed" }
        }
    }
}

function Save-Download([string]$Url, [string]$Out) {
    try {
        Invoke-WebRequest -Uri $Url -OutFile $Out -UseBasicParsing -TimeoutSec 300
    } catch {
        Exit-Error "download failed ($(Get-Message $_)): $Url"
    }
    if (-not [IO.File]::Exists($Out) -or (New-Object IO.FileInfo $Out).Length -eq 0) {
        Exit-Error "downloaded file is empty: $Url"
    }
}

function Test-LegacyConfig([string]$Name, [byte[]]$Found) {
    if ($null -eq $Stage) { return $false }
    $legacyDir = [IO.Path]::Combine($Stage, 'legacy')
    [void][IO.Directory]::CreateDirectory($legacyDir)
    $legacyFile = [IO.Path]::Combine($legacyDir, $Name)
    Save-Download "$BaseUrl/$LegacyRef/configs/$Name" $legacyFile
    return Test-SameText $Found ([IO.File]::ReadAllBytes($legacyFile))
}

# Copy the edited $Path to a free $Path.local-<time>; return that name.
function Backup-Edit([string]$Path) {
    $base = $Path + '.local-' + (Get-Date -Format 'yyyyMMddHHmmss')
    $backup = $base
    $n = 0
    while ([IO.File]::Exists($backup) -or [IO.Directory]::Exists($backup) -or (Test-Link $backup)) {
        $n++
        $backup = "$base-$n"
    }
    [IO.File]::Copy($Path, $backup, $false)
    [IO.File]::SetLastWriteTimeUtc($backup, [IO.File]::GetLastWriteTimeUtc($Path))
    return $backup
}

# The command that reruns this installer with -Force. A download takes the
# installer from main, as the README does, and only what it installs from
# PYMOLSCRIPTS_REF: the installer at an older ref has no -Force, or is none.
function Get-OverrideCommand {
    $options = '-Force'
    if ($null -ne $Prefix) { $options += ' -Prefix ' + (ConvertTo-Quoted $Dir) }
    if ($null -ne $Client) { $options += " -Client $Client" }
    if ($null -eq $Stage) {
        return "$Shell -NoProfile -ExecutionPolicy Bypass -File $(ConvertTo-Quoted $PSCommandPath) $options"
    }
    # Keep the shell open on failure. Restore its environment even if the
    # download or installer fails, without swallowing the child's exit status.
    $url = ConvertTo-Quoted "$BaseUrl/main/install.ps1"
    return '& { $ErrorActionPreference = ''Stop''; ' +
        '$f = Join-Path ([IO.Path]::GetTempPath()) ([IO.Path]::GetRandomFileName() + ''.ps1''); ' +
        '$r = $env:PYMOLSCRIPTS_REF; $u = $env:PYMOLSCRIPTS_BASE_URL; ' +
        '[IO.File]::Open($f, ''CreateNew'').Dispose(); try { ' +
        "`$env:PYMOLSCRIPTS_REF = $(ConvertTo-Quoted $Ref); `$env:PYMOLSCRIPTS_BASE_URL = $(ConvertTo-Quoted $BaseUrl); " +
        "Invoke-WebRequest -UseBasicParsing -OutFile `$f $url; " +
        'if (!(Get-Item -LiteralPath $f).Length) { throw ''Empty installer'' }; ' +
        "$Shell -NoProfile -ExecutionPolicy Bypass -File `$f $options; " +
        'if ($LASTEXITCODE -ne 0) { throw "Installer exited with code $LASTEXITCODE" } ' +
        '} finally { $env:PYMOLSCRIPTS_REF = $r; $env:PYMOLSCRIPTS_BASE_URL = $u; [IO.File]::Delete($f) } }'
}

# At most 18 lines (10 without -Client), so that a caller keeping the last 20
# lines keeps it all.
function Write-Edits {
    $lines = @("${Prog}: stopped: a local edit would be overwritten; nothing was changed.")
    $editedNames = @($Names | Where-Object { $State[$_].Action -eq 'edited' })
    foreach ($name in $editedNames) {
        $s = $State[$name]
        $dest = [IO.Path]::Combine($Dir, $name)
        $record = [IO.Path]::Combine($RecordDir, $name)
        if ($s.Link) {
            $lines += "  edited: $dest (a symlink; -Force replaces it, not its target)"
        } else {
            $lines += "  edited: $dest"
        }
        $q = (ConvertTo-Quoted $record), (ConvertTo-Quoted $dest)
        if ($null -ne $s.Recorded -and $OnWindows) {
            # @(): Get-Content of an empty file is $null, which Compare-Object refuses.
            $lines += "    see the edit: Compare-Object @(Get-Content -LiteralPath $($q[0])) @(Get-Content -LiteralPath $($q[1]))"
        } elseif ($null -ne $s.Recorded -and (Get-Command -Name diff -CommandType Application -ErrorAction Ignore)) {
            $lines += "    see the edit: diff -u $($q[0]) $($q[1])"
        } elseif ($null -ne $Stage) {
            $lines += "    compare with: $BaseUrl/$Ref/$(Get-Source $name)"
        } else {
            $lines += "    compare with: $(Get-SourceFile $Src $name)"
        }
    }
    if (@($editedNames | Where-Object { $Configs -contains $_ })) {
        $lines += 'To keep an edit, commit it to configs/ in PyMOLScripts (the next run then'
        $lines += "finds it current), or move host-only settings to $([IO.Path]::Combine($Dir, '.pymolrc.local.pml')),"
        $lines += 'which PyMOL runs after both files and this installer never touches.'
    }
    if (@($editedNames | Where-Object { $Configs -notcontains $_ })) {
        $lines += 'To keep a skill edit, commit it to skills/pymol-figures/ in PyMOLScripts (the'
        $lines += 'next run then finds it current), or move it to a skill with another name.'
    }
    $lines += 'To overwrite instead, keeping each edited file as <name>.local-<time>:'
    $lines += '  ' + (Get-OverrideCommand)
    foreach ($line in $lines) { [Console]::Error.WriteLine($line) }
}

# --- arguments ---------------------------------------------------------------

$Prefix = $null
$Client = $null
$Force = $false
$i = 0
while ($i -lt $args.Count) {
    $arg = [string]$args[$i]
    if ($arg -match '^(-|--)prefix$') {
        if ($i + 1 -ge $args.Count) { Exit-Usage '-Prefix needs a directory' }
        $Prefix = [string]$args[$i + 1]
        $i += 2
        continue
    }
    if ($arg -match '^(-|--)client$') {
        if ($i + 1 -ge $args.Count) { Exit-Usage '-Client needs codex, claude or all' }
        $Client = [string]$args[$i + 1]
        if (@('codex', 'claude', 'all') -cnotcontains $Client) { # as install.sh does
            Exit-Usage "-Client needs codex, claude or all: '$Client'"
        }
        $i += 2
        continue
    }
    if ($arg -match '^(-|--)force$') {
        $Force = $true
        $i++
        continue
    }
    if ($arg -match '^(-h|-help|--help|-\?)$') {
        Write-Usage
        exit 0
    }
    if ($arg.StartsWith('-')) { Exit-Usage "unknown option: $arg" }
    Exit-Usage "unexpected argument: $arg"
}

if ($null -ne $Prefix) {
    if (-not (Test-AbsolutePath $Prefix)) {
        Exit-Usage "-Prefix must be an absolute path: '$Prefix'"
    }
    $Dir = $Prefix
} else {
    $Dir = [Environment]::GetEnvironmentVariable($HomeVariable)
    if ([string]::IsNullOrEmpty($Dir)) {
        Exit-Error "$HomeVariable is not set; pass -Prefix DIR"
    }
    if (-not (Test-AbsolutePath $Dir)) {
        Exit-Error "$HomeVariable is not an absolute path: $Dir; pass -Prefix DIR"
    }
}
$RecordDir = Get-RecordDir $Dir

# The files to install, named relative to $Dir.
$Names = $Configs
$FilesShown = '.pymolrc and .pymolrc.py'
if ($null -ne $Client) { $FilesShown = '.pymolrc, .pymolrc.py and the pymol-figures skill' }
if (@('codex', 'all') -contains $Client) {
    $skill = [IO.Path]::Combine('.codex', 'skills', 'pymol-figures')
    $Names += [IO.Path]::Combine($skill, 'SKILL.md')
    $Names += [IO.Path]::Combine($skill, 'agents', 'openai.yaml')
}
if (@('claude', 'all') -contains $Client) {
    $Names += [IO.Path]::Combine('.claude', 'skills', 'pymol-figures', 'SKILL.md')
}

$Stage = $null # download staging directory under the system temp directory
$State = @{}   # what is known and staged for each of $Names
try {
    try {
        # --- preflight: refuse what a rename cannot replace ------------------
        if ([IO.File]::Exists($Dir) -and -not [IO.Directory]::Exists($Dir)) {
            Exit-Error "$Dir exists and is not a directory"
        }
        foreach ($name in $Names) {
            $barrier = Get-Barrier $name
            if ($null -ne $barrier) {
                [Console]::Error.WriteLine("${Prog}: stopped: $barrier is a symlink or not a directory; nothing was changed.")
                [Console]::Error.WriteLine('Put a directory in its place and rerun, or leave that client out.')
                exit 3
            }
            $dest = [IO.Path]::Combine($Dir, $name)
            if (Test-DirectoryEntry $dest) {
                Exit-Error "$dest is a directory or a link to one; remove it and rerun"
            }
            $record = [IO.Path]::Combine($RecordDir, $name)
            if (Test-DirectoryEntry $record) {
                Exit-Error "$record is not a regular file; remove it and rerun"
            }
        }

        # --- source ------------------------------------------------------------
        # Run from a file named install.ps1 in a git checkout: install its files.
        $Src = $null
        if ($PSCommandPath -and [IO.Path]::GetFileName($PSCommandPath) -eq 'install.ps1') {
            $root = [IO.Path]::GetDirectoryName($PSCommandPath)
            $git = [IO.Path]::Combine($root, '.git')
            $missing = @($Names | Where-Object { -not [IO.File]::Exists((Get-SourceFile $root $_)) })
            if (([IO.Directory]::Exists($git) -or [IO.File]::Exists($git)) -and $missing.Count -eq 0) {
                # In a shared directory such as C:\Temp or /tmp anyone can create
                # .git and configs beside a copy of this script, so only the
                # user's own are a checkout.
                $Src = $root
                foreach ($name in $Names) {
                    $mine = Test-Mine $git
                    $path = $root
                    foreach ($part in (Get-Source $name).Split('/')) {
                        $path = [IO.Path]::Combine($path, $part)
                        $mine = $mine -and (Test-Mine $path)
                    }
                    if ($mine) { continue }
                    $ignored = [IO.Path]::Combine($root, (Get-Source $name).Split('/')[0])
                    [Console]::Error.WriteLine("${Prog}: note: ignoring ${ignored}: it, its files and .git must be yours and no symlinks; downloading instead")
                    $Src = $null
                    break
                }
            }
        }
        if ($null -eq $Src) {
            if ($PSVersionTable.PSEdition -eq 'Desktop') {
                # raw.githubusercontent.com needs TLS 1.2, which .NET Framework
                # may not offer by default.
                [Net.ServicePointManager]::SecurityProtocol =
                    [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
            }
            $BaseUrl = $env:PYMOLSCRIPTS_BASE_URL
            if ([string]::IsNullOrEmpty($BaseUrl)) { $BaseUrl = $DefaultBaseUrl }
            $BaseUrl = $BaseUrl.TrimEnd('/')
            $Ref = $env:PYMOLSCRIPTS_REF
            if ([string]::IsNullOrEmpty($Ref)) { $Ref = 'main' }
            $tmpRoot = [IO.Path]::GetTempPath()
            try {
                $Stage = [IO.Path]::Combine($tmpRoot, 'pymolscripts-install.' + [IO.Path]::GetRandomFileName())
                [void][IO.Directory]::CreateDirectory($Stage)
            } catch {
                Exit-Error "cannot create a temporary directory in ${tmpRoot}: $(Get-Message $_)"
            }
            foreach ($name in $Names) {
                $file = Get-SourceFile $Stage $name
                if ([IO.File]::Exists($file)) { continue } # both clients get one SKILL.md
                [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($file))
                Save-Download "$BaseUrl/$Ref/$(Get-Source $name)" $file
            }
            $Src = $Stage
        }

        # --- classify ------------------------------------------------------------
        # The record is read before the file: every run renames a file before
        # its record, so a concurrent run can never pair an old file with a
        # newer record and make it look edited.
        $needed = $false # files or records to write
        foreach ($name in $Names) {
            $dest = [IO.Path]::Combine($Dir, $name)
            $record = [IO.Path]::Combine($RecordDir, $name)
            $upstream = [IO.File]::ReadAllBytes((Get-SourceFile $Src $name))
            $recorded = $null
            if ([IO.File]::Exists($record)) { $recorded = [IO.File]::ReadAllBytes($record) }
            $stale = ($null -eq $recorded) -or -not (Test-SameBytes $recorded $upstream)
            $isLink = Test-Link $dest
            $found = Read-Bytes $dest
            if ($null -eq $found) {
                $action = 'install'
            } elseif (Test-SameBytes $found $upstream) {
                $action = 'current'
            } elseif (Test-SameText $found $upstream) {
                $action = 'update'
            } elseif ($null -ne $recorded) {
                $action = if (Test-SameText $found $recorded) { 'update' } else { 'edited' }
            } elseif ($Configs -contains $name) {
                $action = 'unrecorded'
            } else {
                $action = 'edited' # only the configs were ever installed without a record
            }
            $State[$name] = @{
                Action = $action; Found = $found; Link = $isLink; Stale = $stale
                Upstream = $upstream; Recorded = $recorded
                Work = $null    # its staging directory, beside the file
                Partial = $null # its new record, beside the old one
                Backup = $null  # what an edited file was kept as
            }
            if ($action -ne 'current' -or $stale) { $needed = $true }
        }

        # Resolve unrecorded differences only after every file has been read.
        if ($State.Values.Action -contains 'unrecorded') {
            $knownPair = Test-HistoricalPair $State
            foreach ($name in $Names) {
                $s = $State[$name]
                if ($s.Action -ne 'unrecorded') { continue }
                $s.Action = if ($knownPair -or (Test-LegacyConfig $name $s.Found)) { 'update' } else { 'edited' }
            }
        }

        # --- stop for a local edit ---------------------------------------------
        if (($State.Values.Action -contains 'edited') -and -not $Force) {
            Write-Edits
            exit 3
        }
        if (-not $needed) {
            Write-Status "$FilesShown in $Dir are already current"
            exit 0
        }

        # --- write ---------------------------------------------------------------
        # The record directories come first, so that a broken state directory
        # stops the run before anything in DIR changes.
        foreach ($name in $Names) {
            $parent = [IO.Path]::GetDirectoryName([IO.Path]::Combine($RecordDir, $name))
            try {
                New-PrivateDirectory $parent
            } catch {
                Exit-Error "cannot create ${parent}: $(Get-Message $_)"
            }
        }

        # Stage every new file and record beside the one it replaces.
        foreach ($name in $Names) {
            $s = $State[$name]
            if ($s.Action -ne 'current') {
                $barrier = Get-Barrier $name
                if ($null -ne $barrier) {
                    Exit-Error "$barrier changed while installing; nothing was changed, rerun to check it again"
                }
                $parent = [IO.Path]::GetDirectoryName([IO.Path]::Combine($Dir, $name))
                if (-not [IO.Directory]::Exists($parent)) {
                    try {
                        [void][IO.Directory]::CreateDirectory($parent)
                    } catch {
                        Exit-Error "cannot create ${parent}: $(Get-Message $_)"
                    }
                }
                try {
                    $s.Work = [IO.Path]::Combine($parent, '.pymolscripts-install.' + [IO.Path]::GetRandomFileName())
                    New-PrivateDirectory $s.Work
                } catch {
                    Exit-Error "cannot create a temporary directory in ${parent}: $(Get-Message $_)"
                }
                $tmp = [IO.Path]::Combine($s.Work, [IO.Path]::GetFileName($name) + '.new')
                try {
                    [IO.File]::WriteAllBytes($tmp, $s.Upstream)
                } catch {
                    Exit-Error "cannot write ${tmp}: $(Get-Message $_)"
                }
            }
            if ($s.Stale) {
                $parent = [IO.Path]::GetDirectoryName([IO.Path]::Combine($RecordDir, $name))
                try {
                    $s.Partial = [IO.Path]::Combine($parent, '.record.' + [IO.Path]::GetRandomFileName())
                    [IO.File]::WriteAllBytes($s.Partial, $s.Upstream)
                } catch {
                    Exit-Error "cannot write a record in ${parent}: $(Get-Message $_); nothing was changed"
                }
            }
        }

        # Every backup before the first rename, so that a backup that fails
        # stops the run with nothing replaced.
        foreach ($name in $Names) {
            $s = $State[$name]
            if ($s.Action -ne 'edited' -or $s.Link) { continue }
            $dest = [IO.Path]::Combine($Dir, $name)
            try {
                $s.Backup = Backup-Edit $dest
            } catch {
                Exit-Error "cannot copy $dest to a backup: $(Get-Message $_)"
            }
        }

        # Each record right after its file, and only then the message: a file
        # without its record would look edited to a later run.
        $wrote = $false
        foreach ($name in $Names) {
            $s = $State[$name]
            $dest = [IO.Path]::Combine($Dir, $name)
            $replace = $s.Action -ne 'current'
            if ($replace) {
                $barrier = Get-Barrier $name
                if ($null -ne $barrier) {
                    Exit-Error "$barrier changed while installing; nothing more was changed, rerun to check it again"
                }
                # Narrow the window for an edit made since the file was read.
                $now = Read-Bytes $dest
                $unchanged = if ($s.Action -eq 'install') { $null -eq $now } else {
                    ($null -ne $now) -and (Test-SameBytes $now $s.Found)
                }
                if (-not $unchanged) {
                    if (($null -eq $now) -or -not (Test-SameBytes $now $s.Upstream)) {
                        Exit-Error "$dest changed while installing; nothing more was changed, rerun to check it again"
                    }
                    $replace = $false # another run installed it meanwhile
                }
            }
            if ($replace) {
                if (Test-DirectoryEntry $dest) {
                    Exit-Error "$dest is a directory or a link to one; remove it and rerun"
                }
                try {
                    Move-Replace ([IO.Path]::Combine($s.Work, [IO.Path]::GetFileName($name) + '.new')) $dest
                } catch {
                    Exit-Error "cannot rename into ${dest}: $(Get-Message $_)"
                }
            }
            if ($s.Stale) {
                $record = [IO.Path]::Combine($RecordDir, $name)
                try {
                    Move-Replace $s.Partial $record
                } catch {
                    Exit-Error "cannot write the record ${record}: $(Get-Message $_)"
                }
            }
            if (-not $replace) { continue }
            $verb = if ($s.Action -eq 'install') { 'installed' } else { 'updated' }
            $note = if ($s.Action -eq 'install') { '' } elseif ($s.Link) {
                ' (replaced a symlink; its target is untouched)'
            } elseif ($s.Action -eq 'edited') {
                " (kept the edited file as $($s.Backup))"
            } else { '' }
            Write-Status "$verb $dest$note"
            $wrote = $true
        }
        if (-not $wrote) {
            Write-Status "$FilesShown in $Dir are already current"
        }
    } catch {
        Exit-Error (Get-Message $_)
    }
} finally {
    foreach ($tmpDir in @($State.Values | ForEach-Object { $_.Work }) + $Stage) {
        if ($tmpDir -and [IO.Directory]::Exists($tmpDir)) {
            try {
                [IO.Directory]::Delete($tmpDir, $true)
            } catch {
                [Console]::Error.WriteLine("${Prog}: warning: cannot remove ${tmpDir}: $(Get-Message $_)")
            }
        }
    }
    foreach ($s in $State.Values) {
        if ($s.Partial -and [IO.File]::Exists($s.Partial)) {
            try { [IO.File]::Delete($s.Partial) } catch { }
        }
    }
}
exit 0
