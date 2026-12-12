#!/bin/sh
# Owner-run, disposable VB-161G3 preflight. Pass a local image ID and two verified test roots.
set -eu
if [ "$#" -eq 2 ] && [ "$1" = --verify-only ]; then
    image=$2
elif [ "$#" -eq 3 ]; then
    image=$1
else
    echo "usage: $0 IMAGE_ID CANARY_ROOT RC_DATA_ROOT | --verify-only IMAGE_ID" >&2
    exit 2
fi
manifest=VB-161G3-owner.sha256
expected=$(sed -n 's/^\([0-9a-f]\{64\}\)  scripts\/probe_zfs_identity\.sh$/\1/p' "$manifest")
actual=$(sha256sum "$0")
if [ "${actual%% *}" != "$expected" ]; then
    echo "Probe checksum mismatch" >&2
    exit 1
fi
index=$(sed -n 's/^# image_id \(sha256:[0-9a-f]\{64\}\)$/\1/p' "$manifest")
config=$(sed -n 's/^# config_id \(sha256:[0-9a-f]\{64\}\)$/\1/p' "$manifest")
source_hash=$(sed -n 's/^# source_sha256 \([0-9a-f]\{64\}\)$/\1/p' "$manifest")
layers=$(sed -n 's/^# diff_ids //p' "$manifest")
if [ -z "$image" ] || { [ "$image" != "$index" ] && [ "$image" != "$config" ]; }; then
    echo "Expected the reviewed immutable image ID" >&2
    exit 1
fi
[ -n "$index" ] && [ -n "$config" ] && [ -n "$source_hash" ] && [ -n "$layers" ] || {
    echo "Incomplete image provenance" >&2
    exit 1
}
format='{{.Id}} {{.Os}}/{{.Architecture}} {{index .Config.Labels "org.vaultbridge.source-sha256"}}{{range .RootFS.Layers}} {{.}}{{end}}'
observed=$(docker image inspect --format "$format" "$image")
if [ "$observed" != "$image linux/amd64 $source_hash $layers" ]; then
    echo "Reviewed immutable image ID, platform, source or layers mismatch" >&2
    exit 1
fi
echo "Verified $observed"
if [ "$#" -eq 2 ]; then exit 0; fi
cid=
cleanup() {
    if [ -n "$cid" ]; then docker rm -f "$cid" >/dev/null; fi
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
create_probe() {
    cid=$(docker create --pull=never --read-only --network none --no-healthcheck --cap-drop ALL \
        --security-opt no-new-privileges --user 568:568 \
        --mount "type=bind,src=$1,dst=/vault,readonly,bind-recursive=disabled" \
        --mount "type=bind,src=$2,dst=/data,readonly,bind-recursive=disabled" \
        --entrypoint sleep "$image" 300)
    docker start "$cid" >/dev/null
}
observe() {
    docker exec "$cid" python -B -c '
import json, os, sys
from pathlib import Path
from app.core.storage_identity import confirm_directory, verify_directory, _identity

expected = ["00751828837f8aca", "00a1cac370bd23fc"]
previous = json.loads(sys.argv[1])
receipts = []
for i, path in enumerate(map(Path, ["/vault", "/data"])):
    if not os.statvfs(path).f_flag & os.ST_RDONLY:
        raise SystemExit("Writable test mount")
    receipt = confirm_directory(path, mounted=True)
    if receipt["identity"][:2] != ["linux-zfs", expected[i]]:
        raise SystemExit("Unexpected ZFS identity for " + str(path))
    verify_directory(path, previous[i] if previous else receipt)
    print(path, "mount", _identity(path, mount_root=True)[0], file=sys.stderr)
    receipts.append(receipt)
print(json.dumps(receipts))
' "$1"
}
create_probe "$2" "$3"
first=$(observe '[]')
echo "Initial $first"
docker restart -t 1 "$cid" >/dev/null
second=$(observe "$first")
echo "Restart $second"
cleanup
cid=
create_probe "$2" "$3"
third=$(observe "$first")
echo "Recreation $third"
[ "$first" = "$second" ] && [ "$first" = "$third" ] || exit 1
echo "PASS $image"
