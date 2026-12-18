#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

FE_RELEASE="$ROOT/release/fe-candidate-0.1.1"
PDK_ROOT="$HOME/.volare/volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af"
IMAGE="ghcr.io/efabless/openlane2@sha256:1c85892f7e745780c4c6bf634205f53761e34e1eab124b057889975cc5908000"

mkdir -p "$ROOT/pd/build"

MODE="${2:-batch}"

if [[ "$MODE" == "gui" ]]; then
    ARGS=(-gui)
else
    ARGS=(-exit)
fi

docker run --rm --pull=never \
    --platform=linux/amd64 \
    --user "$(id -u):$(id -g)" \
    -e HOME=/tmp \
    -e DISPLAY \
    -v /tmp/.X11-unix:/tmp/.X11-unix:rw \
    -v "$FE_RELEASE":/release:ro \
    -v "$PDK_ROOT":/sky-pdk:ro \
    -v "$ROOT/pd":/pd:rw \
    --entrypoint openroad \
    "$IMAGE" "${ARGS[@]}" "/pd/$1" \
    2>&1 | tee "$ROOT/pd/build/${1%.tcl}.log"