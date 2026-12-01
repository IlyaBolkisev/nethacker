#!/usr/bin/env bash
# Run from a clone of IlyaBolkisev/nethacker with the base commit available.
set -euo pipefail
seed=${1:?pass public seed 0..14}
[[ "$seed" =~ ^([0-9]|1[0-4])$ ]]
destination=${2:?pass a fresh output directory}
mkdir "$destination"
out=$(cd "$destination" && pwd)
repo=$(git rev-parse --show-toplevel)
study=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
base=23037e2ad9d1b7762185ddadd8565adc68043d6f
image=ghcr.io/dunnolab/nethackers-arena@sha256:202125426ccd8984bb4b640240ce72d3d8154fb6652eadb44719bfe3d584274a
for variant in base pick pet tin; do
    mkdir -p "$tmp/bots/$variant"
    git -C "$repo" -c core.autocrlf=false archive "$base" | tar -xC "$tmp/bots/$variant"
    if [[ "$variant" != base ]]; then
        patch --quiet -p1 -d "$tmp/bots/$variant" < "$study/patches/$variant.patch"
    fi
done
chmod a+rX -R "$tmp/bots"
chmod 777 "$out"
for variant in base pet tin; do
    docker run --rm --platform linux/amd64 --network none --read-only --tmpfs /tmp:rw,noexec,nosuid,size=1g \
        --user 65534:65534 --cap-drop ALL --security-opt no-new-privileges --pids-limit 128 --memory 5g \
        -e HOME=/tmp -e PYTHONHASHSEED=0 -e PYTHONWARNINGS=ignore::RuntimeWarning \
        -e OPENBLAS_NUM_THREADS=1 -e OMP_NUM_THREADS=1 \
        -v "$tmp/bots:/bots:ro" -v "$study/record.py:/tools/record.py:ro" -v "$out:/out" \
        --entrypoint python "$image" /tools/record.py "$seed" "$variant"
done
