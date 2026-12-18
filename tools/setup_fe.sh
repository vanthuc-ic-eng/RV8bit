#!/usr/bin/env bash
# Minimal Volare release subset for OpenLane FE12. No sudo and no system installs.
set -euo pipefail
cd "$(dirname "$0")/.."
revision=0fe599b2afb6708d281543108caf8310912f54af
base="https://github.com/chipfoundry/volare/releases/download/sky130-$revision"
image=ghcr.io/efabless/openlane2@sha256:1c85892f7e745780c4c6bf634205f53761e34e1eab124b057889975cc5908000
for cmd in docker curl tar zstd sha256sum; do
    command -v "$cmd" >/dev/null || { echo "Missing $cmd"; exit 1; }
done
docker pull --platform linux/amd64 "$image"
python3 -c 'from tools import ol; ol.migrate_legacy()'
dest="$(python3 -c 'from tools import ol; print(ol.cache_root())')"
mkdir -p "$(dirname "$dest")"
if [[ ! -d $dest ]]; then
    tmp=$(mktemp -d "$(dirname "$dest")/download.XXXXXXXX")
    trap 'rm -rf -- "$tmp"' EXIT
    mkdir "$tmp/pdk"
    while read -r digest archive; do
        curl --fail --show-error --location --retry 3 "$base/$archive" -o "$tmp/$archive"
        printf '%s  %s\n' "$digest" "$tmp/$archive" | sha256sum -c -
        tar --zstd --no-same-owner -xf "$tmp/$archive" -C "$tmp/pdk" || exit 1
    done < tools/pdk.sha256
    mv -T "$tmp/pdk" "$dest"
fi
SKY130_PDK_ROOT="$dest" python3 scripts/fe.py doctor
