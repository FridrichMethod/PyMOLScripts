#!/bin/sh
# Install the PyMOL startup files configs/.pymolrc and configs/.pymolrc.py as
# DIR/.pymolrc and DIR/.pymolrc.py, where DIR is --prefix or $HOME. With
# --client, also install the agent skill skills/pymol-figures for that client:
#   codex   DIR/.agents/skills/pymol-figures/SKILL.md and agents/openai.yaml
#   claude  DIR/.claude/skills/pymol-figures/SKILL.md
#   all     both
# Without it, nothing is created or changed in DIR/.agents and DIR/.claude.
#
#   (installer=$(curl -fsSL https://raw.githubusercontent.com/FridrichMethod/PyMOLScripts/main/install.sh) &&
#     [ -n "$installer" ] && printf '%s\n' "$installer" | sh -s)
#   # from a clone: install the clone's copies
#   ./install.sh [--prefix DIR] [--client codex|claude|all] [--force]
#
# Source: the configs/ directory next to this script (with --client, skills/
# too) when the script is named install.sh, sits in a git checkout (.git next
# to it) that holds every selected file, and .git, those files and the
# directories that lead to them belong to the user running it and are not
# symlinks; otherwise every file is downloaded (curl, or wget without curl)
# from
#   ${PYMOLSCRIPTS_BASE_URL:-https://raw.githubusercontent.com/FridrichMethod/PyMOLScripts}/${PYMOLSCRIPTS_REF:-main}/configs/<name>
# or, for the skill, .../skills/pymol-figures/<name>.
# A copy run from a shared directory such as /tmp therefore never installs a
# .git and configs/ that someone else put next to it, whatever its name.
#
# The same command installs and updates. After writing a file it keeps a copy
# of the bytes it wrote, the record, at
#   ${XDG_STATE_HOME:-$HOME/.local/state}/pymolscripts/installed<DIR>/<name>
# (XDG_STATE_HOME only when it is absolute), in a directory created private.
# Before writing anything it classifies every selected file, treating CRLF as
# LF because PyMOL's File > Edit pymolrc saves the CRLF configs with LF:
#   - absent, or a dangling symlink: installed;
#   - byte-identical to the new upstream: left alone, and only recorded;
#   - otherwise equal to the new upstream, to the record or, for a config with
#     no record, to a known release pair or the legacy download: updated;
#   - anything else is a local edit: nothing at all is written, a message on
#     stderr says how to keep or overwrite the edit, and the exit status is 3.
# --force overwrites local edits after copying each edited regular file to
# DIR/<name>.local-YYYYmmddHHMMSS (plus -N when taken), a name PyMOL never
# runs, as a hard link to a private copy, which never writes through a link
# someone else put at that name; an edited symlink is replaced and its target
# left untouched.
# Host-only settings belong in DIR/.pymolrc.local.pml, which PyMOL runs after
# both files and this installer never touches.
# A symlink, or anything else that is not a directory, in place of a directory
# between DIR and a skill file is never written through, not even with
# --force: nothing at all is written and the exit status is 3. Other files in
# the skill directories are left alone.
#
# Each changed file is written to a temporary directory in the directory it
# belongs in and renamed into place, which replaces a symlink instead of
# writing through it, also where DIR/.agents or DIR/.claude is a mount of its
# own. Nothing is renamed until every file was fetched and every new file,
# record and backup is written, so a directory that cannot be written to stops
# the run with nothing replaced. Each file's record is then renamed into place
# right after the file, with HUP, INT, QUIT, TERM and PIPE ignored, so a run
# that stops part way leaves a record that matches each file. Only after a
# kill -9 or a crash part way can a later run report a file as edited that
# nobody edited.
#
# Exit status: 0 success (including "already current"), 1 error, 2 usage
# error, 3 stopped for a local edit or a link to a client directory (nothing
# was changed).

set -u

prog=install.sh
default_base_url=https://raw.githubusercontent.com/FridrichMethod/PyMOLScripts
# Download fallback for individual files written before records existed.
legacy_ref=41785ca151497dce4e613ef9e19f812102a7b564

usage() {
    cat <<'EOF'
Usage: install.sh [--prefix DIR] [--client codex|claude|all] [--force]

Install PyMOLScripts' .pymolrc and .pymolrc.py into DIR (default: $HOME) and,
with --client, the pymol-figures skill for Codex, Claude Code or both.
Rerun the same command to update; files that are already current are left
untouched. A copy of what was installed is kept under
${XDG_STATE_HOME:-$HOME/.local/state}/pymolscripts. A file that differs from
it and from the new upstream is a local edit: the run then writes nothing,
says how to keep or overwrite the edit, and exits 3. With sha256sum or
shasum the installer can recognize unrecorded pairs copied from v0.1.0,
v0.1.1 or the last installer without records. Put host-only settings in
DIR/.pymolrc.local.pml. PyMOL runs it after both files and this installer
never touches it.

Options:
  --prefix DIR  absolute directory to install into (default: $HOME)
  --client codex|claude|all
                also install the pymol-figures skill in
                DIR/.agents/skills, DIR/.claude/skills or both
  --force       overwrite local edits, first copying each edited file to
                DIR/<name>.local-YYYYmmddHHMMSS
  -h, --help    show this help and exit

Environment:
  PYMOLSCRIPTS_REF       branch, tag or commit to download (default: main)
  PYMOLSCRIPTS_BASE_URL  download base URL
                         (default: https://raw.githubusercontent.com/FridrichMethod/PyMOLScripts)
  XDG_STATE_HOME         where the copies are kept (default: $HOME/.local/state)

Exit status: 0 done or already current, 1 error, 2 usage error,
3 stopped for a local edit or a linked client directory (nothing was changed).
EOF
}

say() {
    printf 'PyMOLScripts: %s\n' "$*"
}

die() {
    printf '%s: error: %s\n' "$prog" "$*" >&2
    exit 1
}

usage_error() {
    printf '%s: %s\n' "$prog" "$*" >&2
    printf "Try '%s --help'.\n" "$prog" >&2
    exit 2
}

# quote WORD: WORD as one shell word, quoted only when it needs to be.
quote() {
    case $1 in
        '' | *[!A-Za-z0-9_./:@%+=,-]*) ;;
        *)
            printf '%s' "$1"
            return
            ;;
    esac
    q_rest=$1
    q_done=
    while :; do
        case $q_rest in
            *\'*)
                q_done=$q_done${q_rest%%\'*}\'\\\'\'
                q_rest=${q_rest#*\'}
                ;;
            *) break ;;
        esac
    done
    printf "'%s%s'" "$q_done" "$q_rest"
}

# set_client VALUE: check the value of --client and keep it in client.
set_client() {
    case $1 in
        codex | claude | all) client=$1 ;;
        *) usage_error "--client needs codex, claude or all: '$1'" ;;
    esac
}

# --- arguments -------------------------------------------------------------

prefix=
prefix_set=0
force=0
client=
while [ $# -gt 0 ]; do
    case $1 in
        --prefix)
            [ $# -ge 2 ] || usage_error "--prefix needs a directory"
            prefix=$2
            prefix_set=1
            shift 2
            ;;
        --prefix=*)
            prefix=${1#--prefix=}
            prefix_set=1
            shift
            ;;
        --client)
            set_client "${2:-}"
            shift 2
            ;;
        --client=*)
            set_client "${1#--client=}"
            shift
            ;;
        --force)
            force=1
            shift
            ;;
        -h | --help)
            usage
            exit 0
            ;;
        --)
            shift
            [ $# -eq 0 ] || usage_error "unexpected argument: $1"
            ;;
        -*) usage_error "unknown option: $1" ;;
        *) usage_error "unexpected argument: $1" ;;
    esac
done

if [ "$prefix_set" = 1 ]; then
    case $prefix in
        /*) dir=$prefix ;;
        *) usage_error "--prefix must be an absolute path: '$prefix'" ;;
    esac
else
    [ -n "${HOME:-}" ] || die "HOME is not set; pass --prefix DIR"
    case $HOME in
        /*) dir=$HOME ;;
        *) die "HOME is not an absolute path: $HOME; pass --prefix DIR" ;;
    esac
fi
dir=${dir%/}
dir_shown=${dir:-/}

state_home=${XDG_STATE_HOME:-}
case $state_home in
    /*) ;;
    *)
        case ${HOME:-} in
            /*) state_home=$HOME/.local/state ;;
            *) die "cannot locate the record directory; set XDG_STATE_HOME or HOME to an absolute path" ;;
        esac
        ;;
esac
record_dir=${state_home%/}/pymolscripts/installed$dir

# The files to install, named relative to DIR, are the positional parameters
# from here on: unlike a list in a variable, zsh loops over them as sh does.
set -- .pymolrc .pymolrc.py
files_shown='.pymolrc and .pymolrc.py'
[ -z "$client" ] || files_shown='.pymolrc, .pymolrc.py and the pymol-figures skill'
case $client in
    codex | all)
        set -- "$@" .agents/skills/pymol-figures/SKILL.md \
            .agents/skills/pymol-figures/agents/openai.yaml
        ;;
esac
case $client in
    claude | all) set -- "$@" .claude/skills/pymol-figures/SKILL.md ;;
esac

# source_of NAME: set `from` to the path in the repository of DIR/NAME.
source_of() {
    case $1 in
        */*) from=${1#*/} ;; # skills/pymol-figures/..., without the client
        *) from=configs/$1 ;;
    esac
}

# --- preflight: refuse what a rename cannot replace -------------------------

# blocked NAME: a directory between DIR and NAME is a symlink, dangling or
# not, or is no directory. Sets `barrier` to the first one. Nothing is written
# through it, not even with --force: what it leads to is kept somewhere else.
blocked() {
    barrier=$dir
    p_rest=$1
    while [ "$p_rest" != "${p_rest#*/}" ]; do
        barrier=$barrier/${p_rest%%/*}
        p_rest=${p_rest#*/}
        [ ! -L "$barrier" ] || return 0
        # In this order: another run may create the directory meanwhile.
        [ ! -e "$barrier" ] || [ -d "$barrier" ] || return 0
    done
    return 1
}

if [ -e "$dir_shown" ] && [ ! -d "$dir_shown" ]; then
    die "$dir_shown exists and is not a directory"
fi
for name in "$@"; do
    if blocked "$name"; then
        {
            printf '%s: stopped: %s is a symlink or not a directory; nothing was changed.\n' "$prog" "$barrier"
            printf 'Put a directory in its place and rerun, or leave that client out.\n'
        } >&2
        exit 3
    fi
    if [ -d "$dir/$name" ]; then
        die "$dir/$name is a directory or a link to one; remove it and rerun"
    fi
    if [ -e "$dir/$name" ] && [ ! -f "$dir/$name" ]; then
        die "$dir/$name is not a regular file; remove it and rerun"
    fi
    if [ -e "$record_dir/$name" ] && [ ! -f "$record_dir/$name" ]; then
        die "$record_dir/$name is not a regular file; remove it and rerun"
    fi
done

for tool in mktemp od; do
    command -v "$tool" >/dev/null 2>&1 || die "$tool not found; it is needed to install"
done

# read_bytes FILE: keep the checked hex dump in bytes. od is POSIX and
# available on minimal images that lack cmp. Never compare a partial read.
read_bytes() {
    bytes=$(od -An -v -tx1 "$1") || die "cannot read $1"
}

# Delay one byte so only a CR immediately before LF is dropped, even at
# a row boundary in od's output. A bare CR or NUL is part of the edit.
normalized() {
    previous=
    # Split od's hex output into words even in zsh, which does not split $1.
    for byte in $(printf '%s' "$1"); do
        if [ "$previous" != 0d ] || [ "$byte" != 0a ]; then
            printf '%s' "$previous"
        fi
        previous=$byte
    done
    printf '%s' "$previous"
}

same_text() {
    [ "$1" = "$2" ] || [ "$(normalized "$1")" = "$(normalized "$2")" ]
}

# mine PATH: PATH is no symlink and belongs to the user running this script.
# POSIX test has no -O, so the owner comes from ls -n and is compared with id.
uid=
mine() {
    if [ ! -e "$1" ] || [ -L "$1" ]; then
        return 1
    fi
    [ -n "$uid" ] || uid=$(id -u 2>/dev/null) || return 1
    # Only the third field, the numeric owner, is read; names do not matter.
    # shellcheck disable=SC2012
    m_owner=$(ls -dn -- "$1" 2>/dev/null | {
        read -r _ _ m_uid _ && printf '%s' "$m_uid"
    })
    [ -n "$uid" ] && [ "$m_owner" = "$uid" ]
}

# --- source ----------------------------------------------------------------

work=    # a changed file's staging directory, beside the file
stage=   # download staging directory under $TMPDIR, set in download mode
partial= # a file's new record, beside the old one
# Each file's own work and partial, see store. They start out empty because
# the caller may have exported a variable of the same name, and cleanup
# removes what these name.
for slot in rc_ py_ cx_ cy_ cl_; do
    eval "${slot}work= ${slot}partial="
done
# shellcheck disable=SC2317,SC2329 # invoked by the EXIT trap
cleanup() {
    [ -z "$stage" ] || rm -rf "$stage"
    for slot in '' rc_ py_ cx_ cy_ cl_; do # the file being staged, then every stored one
        eval "x_work=\${${slot}work:-} x_partial=\${${slot}partial:-}"
        [ -z "$x_work" ] || rm -rf "$x_work"
        [ -z "$x_partial" ] || rm -f "$x_partial"
    done
}
trap cleanup EXIT
trap 'exit 1' HUP INT QUIT TERM

# fetch URL FILE: download URL into FILE, or exit.
fetch() {
    if [ "$fetcher" = curl ]; then
        curl -fsL --connect-timeout 20 --max-time 300 -o "$2" "$1"
    else
        wget -q -T 30 -O "$2" "$1"
    fi
    fetch_status=$?
    [ "$fetch_status" -eq 0 ] || die "download failed ($fetcher exit $fetch_status): $1"
    [ -s "$2" ] || die "downloaded file is empty: $1"
}

# own FROM: the checkout's FROM and the directories that lead to it are mine.
own() {
    o_path=$1
    while mine "$script_dir/$o_path"; do
        [ "$o_path" != "${o_path%/*}" ] || return 0
        o_path=${o_path%/*}
    done
    return 1
}

# Run from a file named install.sh in a git checkout: install its files.
# When piped to `sh -s`, $0 names the shell.
src=
case $0 in
    install.sh) script_dir=. ;;
    */install.sh) script_dir=${0%/*} ;;
    *) script_dir= ;;
esac
if [ -n "$script_dir" ] && [ -f "$0" ] && [ -e "$script_dir/.git" ]; then
    src=$script_dir
    for name in "$@"; do
        source_of "$name"
        [ -f "$script_dir/$from" ] || src=
    done
fi
if [ -n "$src" ]; then
    # In a shared directory such as /tmp anyone can create .git and configs/
    # beside a copy of this script, so only the user's own are a checkout.
    for name in "$@"; do
        source_of "$name"
        if ! mine "$script_dir/.git" || ! own "$from"; then
            printf '%s: note: ignoring %s: it, its files and .git must be yours and no symlinks; downloading instead\n' \
                "$prog" "$script_dir/${from%%/*}" >&2
            src=
            break
        fi
    done
fi
if [ -z "$src" ]; then
    if command -v curl >/dev/null 2>&1; then
        fetcher=curl
    elif command -v wget >/dev/null 2>&1; then
        fetcher=wget
    else
        die "curl not found (wget would also do); it is needed to download the configs"
    fi
    base_url=${PYMOLSCRIPTS_BASE_URL:-$default_base_url}
    base_url=${base_url%/}
    ref=${PYMOLSCRIPTS_REF:-main}
    tmp_root=${TMPDIR:-/tmp}
    tmp_root=${tmp_root%/}
    stage=$(mktemp -d "$tmp_root/pymolscripts-install.XXXXXX" 2>/dev/null) ||
        die "cannot create a temporary directory in $tmp_root"
    for name in "$@"; do
        source_of "$name"
        [ ! -f "$stage/$from" ] || continue # both clients get one SKILL.md
        mkdir -p "$stage/${from%/*}" || die "cannot write to $stage"
        fetch "$base_url/$ref/$from" "$stage/$from"
    done
    src=$stage
fi

# --- classify --------------------------------------------------------------

# Hash the original bytes directly. Accept both the CRLF and LF digest of
# each file so a failed conversion cannot hide an edit in a partial read.
config_hash() {
    if command -v sha256sum >/dev/null 2>&1; then
        digest=$(sha256sum <"$1") || return 1
    elif command -v shasum >/dev/null 2>&1; then
        digest=$(shasum -a 256 <"$1") || return 1
    else
        return 1
    fi
    printf '%s\n' "${digest%% *}"
}

# Recognize a complete, unrecorded pair only. Check after capturing found
# for each file, so an edit during hashing is caught by unchanged().
known_pair() {
    for p_name in .pymolrc .pymolrc.py; do
        [ ! -e "$record_dir/$p_name" ] && [ ! -L "$record_dir/$p_name" ] || return 1
        [ -f "$dir/$p_name" ] && [ ! -L "$dir/$p_name" ] || return 1
    done
    p_rc=$(config_hash "$dir/.pymolrc") || return 1
    p_py=$(config_hash "$dir/.pymolrc.py") || return 1
    case $p_rc in
        # v0.1.0
        68344d55530d00f0642b5cdb102a15ab9f66ebe69afaa7faf2f7a08c25dd2943 | \
        eff6e151859acce817b23f32441e1dd6684f330d6c509e99434e8e07e0ffee26)
            [ "$p_py" = 0d897158756f4bef85becf07eb595da0dc748d3f2bb223d8aeb815ef9a0dcab0 ] ||
            [ "$p_py" = f9b4d970c58c121366dfcf6bd0fe9c4638d4a514aaf1b9a62ed2d95327d8788d ] ;;
        # v0.1.1 and the last installer without records share the Python hook.
        9e9660dd58ecfe67f58d43d2147ca3f49d9f4c74a07e24806c8a9bd61d13f308 | \
        58eaefba35b3d0bbd3c669389b87789a36019d928f06dfc5cfda37ec90b791b8 | \
        1e957e1bd98859609d6ad401e49ed2fcf0357d22434da877f9e9d05bff7acfe8 | \
        fb8f611d5087acef29068b24578f49703bdfcd55f53826ea28efa8b997575b3d)
            [ "$p_py" = 3c303587a195c19ca3a91ab096e81911d383d537d4599373b00fbafb77d6a81f ] ||
            [ "$p_py" = f3e2f75c22d1b49f421cad66f0bdff65424ecb9d9b9a7400503a4479e8f509cc ] ;;
        *) return 1 ;;
    esac
}

# classify NAME: decide what to do with DIR/NAME. Sets `action` (install,
# current, update or edited), `found` (the bytes there, as a dump), `upstream`
# (the source's bytes, likewise), `link` (1 for a symlink) and `stale` (1 when
# the record must be (re)written).
# The record is read before the file: every run renames a file before its
# record, so a concurrent run can never pair an old file with a newer record
# and make it look edited.
classify() {
    c_dest=$dir/$1
    c_record=$record_dir/$1
    source_of "$1"
    read_bytes "$src/$from"
    upstream=$bytes
    c_has_record=0
    stale=1
    if [ -f "$c_record" ]; then
        read_bytes "$c_record"
        c_has_record=1
        c_recorded=$bytes
        [ "$c_recorded" != "$upstream" ] || stale=0
    fi
    found=
    link=0
    [ ! -L "$c_dest" ] || link=1
    if [ ! -e "$c_dest" ]; then
        action=install
        return 0
    fi
    read_bytes "$c_dest"
    found=$bytes
    action=current
    [ "$found" != "$upstream" ] || return 0
    action=update
    same_text "$found" "$upstream" && return 0
    if [ "$c_has_record" = 1 ]; then
        same_text "$found" "$c_recorded" && return 0
    elif [ "$from" != "configs/$1" ]; then
        : # only the configs were ever installed without a record
    elif known_pair; then
        return 0
    elif [ -n "$stage" ]; then
        [ -d "$stage/legacy" ] || mkdir "$stage/legacy" || die "cannot write to $stage"
        fetch "$base_url/$legacy_ref/configs/$1" "$stage/legacy/$1"
        read_bytes "$stage/legacy/$1"
        same_text "$found" "$bytes" && return 0
    fi
    action=edited
}

# store NAME / load NAME: keep classify's results for NAME, with `kept`, the
# backup of an edited file, `work` and `partial`, and get them back.
slot_of() {
    case $1 in
        .pymolrc) slot=rc_ ;;
        .pymolrc.py) slot=py_ ;;
        .agents/*.md) slot=cx_ ;;
        .agents/*) slot=cy_ ;;
        *) slot=cl_ ;;
    esac
}
store() {
    slot_of "$1"
    for field in action found upstream link stale kept work partial; do
        eval "$slot$field=\$$field"
    done
}
load() {
    slot_of "$1"
    for field in action found upstream link stale kept work partial; do
        eval "$field=\$$slot$field"
    done
}

edited=0
needed=0 # files or records to write
for name in "$@"; do
    classify "$name"
    kept=
    store "$name"
    case $action in
        edited) edited=1 needed=1 ;;
        install | update) needed=1 ;;
    esac
    [ "$stale" = 0 ] || needed=1
done

# --- stop for a local edit ---------------------------------------------------

# The command that reruns this installer with --force. A download takes the
# installer from main, as the README does, and only what it installs from
# PYMOLSCRIPTS_REF: the installer at an older ref has no --force, or is none.
override_command() {
    if [ -z "$stage" ]; then
        case $0 in
            */*) o_cmd="sh $(quote "$0") --force" ;;
            *) o_cmd="sh $(quote "./$0") --force" ;;
        esac
    else
        # Buffer the whole script before starting sh. A direct pipeline
        # would run partial downloads and hide the downloader's exit code.
        case $fetcher in
            curl) o_fetch='curl -fsSL' ;;
            wget) o_fetch='wget -qO-' ;;
        esac
        o_cmd="(installer=\$($o_fetch $(quote "$base_url/main/install.sh"))"
        o_cmd="$o_cmd && [ -n \"\$installer\" ] && printf '%s\\n' \"\$installer\" |"
        o_cmd="$o_cmd PYMOLSCRIPTS_REF=$(quote "$ref")"
        o_cmd="$o_cmd PYMOLSCRIPTS_BASE_URL=$(quote "$base_url")"
        o_cmd="$o_cmd sh -s -- --force"
    fi
    [ "$prefix_set" = 0 ] || o_cmd="$o_cmd --prefix $(quote "$dir_shown")"
    [ -z "$client" ] || o_cmd="$o_cmd --client $client"
    [ -z "$stage" ] || o_cmd="$o_cmd)"
    printf '%s\n' "$o_cmd"
}

# report_edits NAME...: at most 18 lines (10 without --client), so that a
# caller keeping the last 20 lines keeps it all.
report_edits() {
    r_config=0
    r_skill=0
    printf '%s: stopped: a local edit would be overwritten; nothing was changed.\n' "$prog"
    for name in "$@"; do
        load "$name"
        [ "$action" = edited ] || continue
        source_of "$name"
        case $from in
            configs/*) r_config=1 ;;
            *) r_skill=1 ;;
        esac
        if [ "$link" = 1 ]; then
            printf '  edited: %s (a symlink; --force replaces it, not its target)\n' "$dir/$name"
        else
            printf '  edited: %s\n' "$dir/$name"
        fi
        if [ -f "$record_dir/$name" ] && command -v diff >/dev/null 2>&1; then
            printf '    see the edit: diff -u %s %s\n' \
                "$(quote "$record_dir/$name")" "$(quote "$dir/$name")"
        elif [ -n "$stage" ]; then
            printf '    compare with: %s\n' "$base_url/$ref/$from"
        else
            printf '    compare with: %s\n' "$src/$from"
        fi
    done
    if [ "$r_config" = 1 ]; then
        printf 'To keep an edit, commit it to configs/ in PyMOLScripts (the next run then\n'
        printf 'finds it current), or move host-only settings to %s,\n' "$dir/.pymolrc.local.pml"
        printf 'which PyMOL runs after both files and this installer never touches.\n'
    fi
    if [ "$r_skill" = 1 ]; then
        printf 'To keep a skill edit, commit it to skills/pymol-figures/ in PyMOLScripts (the\n'
        printf 'next run then finds it current), or move it to a skill with another name.\n'
    fi
    printf 'To overwrite instead, keeping each edited file as <name>.local-<time>:\n'
    printf '  %s\n' "$(override_command)"
}

if [ "$edited" = 1 ] && [ "$force" = 0 ]; then
    report_edits "$@" >&2
    exit 3
fi
if [ "$needed" = 0 ]; then
    say "$files_shown in $dir_shown are already current"
    exit 0
fi

# --- write -------------------------------------------------------------------

# The record directories come first, so that a broken state directory stops
# the run before anything in DIR changes.
for name in "$@"; do
    record=$record_dir/$name
    err=$(umask 077 && mkdir -p "${record%/*}" 2>&1) || die "cannot create ${record%/*}: $err"
done

# backup NAME: keep the edited DIR/NAME as a free DIR/NAME.local-<time>, and
# set b_path to that name. Another user who can write to DIR could plant a
# link at the name once it was found free, which a copy would follow; so the
# copy is made in the private work directory, beside the file and so on its
# file system, and then hard-linked to the name: link(2) neither follows nor
# replaces an entry that took the name meanwhile.
backup() {
    for tool in cp date ln; do
        command -v "$tool" >/dev/null 2>&1 || die "$tool not found; it is needed for --force"
    done
    b_copy=$work/${1##*/}.local
    err=$(cp -p "$dir/$1" "$b_copy" 2>&1) || die "cannot copy $dir/$1 to $b_copy: $err"
    b_base=$dir/$1.local-$(date +%Y%m%d%H%M%S) || die "date failed"
    b_path=$b_base
    b_n=0
    while :; do
        if [ ! -e "$b_path" ] && [ ! -L "$b_path" ]; then
            if err=$(ln "$b_copy" "$b_path" 2>&1); then
                # Unless a directory, or a link to one, took the name and ln
                # linked the copy inside it.
                [ -L "$b_path" ] || [ ! -f "$b_path" ] || return 0
            elif [ ! -e "$b_path" ] && [ ! -L "$b_path" ]; then
                die "cannot keep $dir/$1 as $b_path: $err; --force needs hard links in ${work%/*} to keep edited files, so nothing was replaced"
            fi
        fi
        b_n=$((b_n + 1))
        b_path=$b_base-$b_n
    done
}

# unchanged NAME: DIR/NAME still holds what classify found there.
unchanged() {
    ! blocked "$1" || return 1
    if [ "$action" = install ]; then
        [ ! -e "$dir/$1" ]
    else
        [ -e "$dir/$1" ] || return 1
        read_bytes "$dir/$1"
        [ "$bytes" = "$found" ]
    fi
}

# put FILE: write into FILE the source's bytes that classify read. A source
# that changed since, by a git pull say, must not end up in a record.
put() {
    err=$(cat "$src/$from" 2>&1 >"$1") || die "cannot write $1: $err"
    read_bytes "$1"
    [ "$bytes" = "$upstream" ] ||
        die "$src/$from changed while installing; nothing was changed, rerun to check it again"
}

# Stage every new file and record beside the one it replaces.
for name in "$@"; do
    load "$name"
    source_of "$name"
    if [ "$action" != current ]; then
        ! blocked "$name" || die "$barrier changed while installing; nothing was changed, rerun to check it again"
        parent=$dir/$name
        parent=${parent%/*}
        if [ ! -d "${parent:-/}" ]; then
            err=$(mkdir -p "$parent" 2>&1) || die "cannot create $parent: $err"
        fi
        work=$(mktemp -d "$parent/.pymolscripts-install.XXXXXX" 2>/dev/null) ||
            die "cannot create a temporary directory in ${parent:-/}"
        put "$work/${name##*/}.new"
    fi
    if [ "$stale" = 1 ]; then
        record=$record_dir/$name
        partial=$(mktemp "${record%/*}/.record.XXXXXX" 2>/dev/null) ||
            die "cannot write a record in ${record%/*}; nothing was changed"
        put "$partial"
    fi
    store "$name"
done

# Every backup before the first rename, so that a backup that fails
# stops the run with nothing replaced.
for name in "$@"; do
    load "$name"
    if [ "$action" = edited ] && [ "$link" = 0 ]; then
        backup "$name"
        kept=$b_path
        store "$name"
    fi
done

# replace NAME: rename the staged file to DIR/NAME and set `verb` and `note`
# to what there is to say, unless another run installed it meanwhile.
replace() {
    dest=$dir/$1
    # Narrow the window for an edit made since classify read the file.
    if ! unchanged "$1"; then
        if [ -e "$dest" ]; then
            read_bytes "$dest"
            [ "$bytes" != "$upstream" ] || return 0
        fi
        die "$dest changed while installing; nothing more was changed, rerun to check it again"
    fi
    [ ! -d "$dest" ] || die "$dest is a directory or a link to one; remove it and rerun"
    err=$(mv -f "$work/${1##*/}.new" "$dest" 2>&1) || die "cannot rename $work/${1##*/}.new to $dest: $err"
    verb=updated
    if [ "$action" = install ]; then
        verb=installed
    elif [ "$link" = 1 ]; then
        note=" (replaced a symlink; its target is untouched)"
    elif [ "$action" = edited ]; then
        note=" (kept the edited file as $kept)"
    fi
}

# Each record right after its file, and only then the message: a file without
# its record would look edited to a later run. From here on a signal, or a
# reader of the messages that is gone, no longer stops the run.
trap '' HUP INT QUIT TERM PIPE
wrote=0
for name in "$@"; do
    load "$name"
    verb=
    note=
    [ "$action" = current ] || replace "$name"
    if [ "$stale" = 1 ]; then
        err=$(mv -f "$partial" "$record_dir/$name" 2>&1) ||
            die "cannot rename $partial to $record_dir/$name: $err"
    fi
    [ -n "$verb" ] || continue
    say "$verb $dir/$name$note"
    wrote=1
done

[ "$wrote" = 1 ] || say "$files_shown in $dir_shown are already current"
exit 0
