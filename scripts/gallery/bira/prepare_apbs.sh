#!/usr/bin/env bash
# Rebuild the potential for BirA chain A. The displayed BTX is excluded.
set -euo pipefail

if (( $# )); then
    echo "Usage: bash scripts/gallery/bira/prepare_apbs.sh" >&2
    exit 2
fi

cd "$(dirname "${BASH_SOURCE[0]}")/../../.."
out="$PWD/build/gallery/bira/2ewn-A"
mkdir -p "$out"
# Never let a failed solver reuse a previous map, including a stale -PE0 file.
work=$(mktemp -d "$out/.prep.XXXXXX")
trap 'rm -rf -- "$work"' EXIT
cd "$work"

check_chain() {
    if ! awk '$1 == "ATOM" && $3 == "CA" { n++ } END { exit n != 318 }' "$1"; then
        echo "Expected 318 alpha carbons from 2EWN chain A in $1" >&2
        exit 1
    fi
}

curl -fsSL --retry 3 -o 2ewn.pdb https://files.rcsb.org/download/2EWN.pdb
awk 'substr($0,1,6) == "ATOM  " && substr($0,22,1) == "A"' 2ewn.pdb > 2ewn_chain.pdb
check_chain 2ewn_chain.pdb

pqr=pdb2pqr
if command -v pdb2pqr30 >/dev/null; then
    pqr=pdb2pqr30
fi
"$pqr" --ff=AMBER --whitespace --drop-water 2ewn_chain.pdb 2ewn.pqr
check_chain 2ewn.pqr

# Fixed PDB2PQR grid for 2EWN A. Use a linearized PB calculation with
# monovalent salt at 0.150 M and write the potential in kT/e.
cat > 2ewn.in <<'APBS'
read
    mol pqr 2ewn.pqr
end
elec
    mg-auto
    dime 161 161 193
    cglen 96.2441 97.2570 124.6277
    fglen 76.6142 77.2100 93.3104
    cgcent mol 1
    fgcent mol 1
    mol 1
    ion charge +1 conc 0.150 radius 2.0
    ion charge -1 conc 0.150 radius 2.0
    lpbe
    bcfl sdh
    pdie 2.0000
    sdie 78.5400
    srfm smol
    chgm spl2
    sdens 10.00
    srad 1.40
    swin 0.30
    temp 298.15
    calcenergy total
    calcforce no
    write pot dx 2ewn
end
print elecEnergy 1 end
quit
APBS

apbs 2ewn.in
if [[ -f 2ewn-PE0.dx ]]; then
    mv 2ewn-PE0.dx 2ewn.dx
fi
# Only the numeric rows of an ASCII OpenDX map contain grid samples.
if [[ ! -s 2ewn.dx ]] || ! awk '
    $1 ~ /^[+.-]?[0-9]/ { n += NF }
    END { exit n != 161 * 161 * 193 }
' 2ewn.dx; then
    echo "Missing or incomplete APBS potential map" >&2
    exit 1
fi
mv 2ewn.in 2ewn.pqr 2ewn.dx "$out/"
echo "Wrote 2ewn.pqr and 2ewn.dx to $out"
