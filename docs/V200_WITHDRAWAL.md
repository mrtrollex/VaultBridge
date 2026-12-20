# Publish v1.7.0 and withdraw the v2.0.0 recommendation

**Blocked. Do not execute now.** Require the [TrueNAS gate and qualification](RELEASE_CHECKLIST.md#v170-development),
independent review, successful CI on the final main commit and subsequent owner
approval of that SHA and both operations. Warn users of `:1` and `:latest` to pin
their existing digest before the change. Coordinate a freeze on other release
edits, publishing, reruns, recovery dispatches and registry writes through readback.

The [publisher](../.github/workflows/publish-ghcr.yml) runs on release publication.
The Git tag alone does not publish an image. Metadata emits only `1.7.0`.
The serialized stable job reads **GitHub Latest at execution time**, even for
recovery of another version. With v1.7.0 selected, its effective command is
`docker buildx imagetools create --tag ghcr.io/mrtrollex/vaultbridge:1.7 --tag ghcr.io/mrtrollex/vaultbridge:1 --tag ghcr.io/mrtrollex/vaultbridge:latest ghcr.io/mrtrollex/vaultbridge:1.7.0`.
**Never run this by hand.** Offline tests of the workflow Bash with stubbed GitHub
and Docker confirmed these targets. Stale Latest v2.0.0 selects 2.x aliases instead.
Malformed or prerelease Latest fails. Prerelease publications skip aliases.

Run the following blocks in order in one Bash process with Git, authenticated
`gh`, jq, Docker and the project Python environment on Linux/amd64. Stop on any
failure. Keep the private evidence directory. Never force, delete or reuse a tag.

## 1. Verify and freeze

```bash
set -euo pipefail
umask 077
export GH_REPO=mrtrollex/VaultBridge
api="repos/$GH_REPO"
image=ghcr.io/mrtrollex/vaultbridge
tag=v1.7.0
audit=$(mktemp -d)
echo "$audit"
read -rp 'Owner-approved main SHA: ' sha
read -rp 'Main push CI run ID: ' ci
[[ $sha =~ ^[0-9a-f]{40}$ && $ci =~ ^[0-9]+$ ]]
[[ $(git remote get-url --push origin) == "https://github.com/$GH_REPO.git" ]]
[[ $(git rev-parse HEAD) == "$sha" ]]
git status --porcelain --untracked-files=all > "$audit/status"
test ! -s "$audit/status"
check_run() {
  gh run view "$1" --json workflowName,event,headBranch,headSha,conclusion,jobs |
    jq -e --arg sha "$sha" --arg name "$2" --arg event "$3" --arg ref "$4" --argjson names "$5" '
      .headSha == $sha and .workflowName == $name and .event == $event and
      .headBranch == $ref and .conclusion == "success" and
      ([.jobs[].name] | sort) == ($names | sort) and all(.jobs[]; .conclusion == "success")'
}
check_run "$ci" CI push main '["python","dashboard-e2e","docker"]'
latest() { gh api "$api/releases/latest" --jq .tag_name; }
[[ $(latest) == v2.0.0 ]]
gh api "$api/releases/479722251" > "$audit/v2.json"
jq -e '.tag_name=="v2.0.0" and .draft==false and .prerelease==false' "$audit/v2.json"
gh api --paginate "$api/releases?per_page=100" --jq '.[].tag_name' > "$audit/releases"
if grep -Fxq "$tag" "$audit/releases"; then exit 1; fi
git ls-remote --tags origin | sort > "$audit/tags"
git tag --list "$tag" > "$audit/local"
test ! -s "$audit/local"
if grep -Fq "refs/tags/$tag" "$audit/tags"; then exit 1; fi
grep -Fx $'4065c83285bc08e50cced9d155b716a21279f090\trefs/tags/v2.0.0^{}' "$audit/tags"
```

Record every public GHCR tag so historical versions and RCs can be compared after each change.

```bash
snapshot() {
  python - "$1" <<'PY'
import hashlib, json, sys, urllib.request as http
repo = "mrtrollex/vaultbridge"
url = "https://ghcr.io/"
token = json.load(http.urlopen(url+"token?service=ghcr.io&scope=repository:"+repo+":pull"))["token"]
def get(path):
    req = http.Request(url+"v2/"+repo+"/"+path, headers={
        "Authorization": "Bearer "+token,
        "Accept": "application/vnd.oci.image.index.v1+json, application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.docker.distribution.manifest.v2+json, application/json"})
    with http.urlopen(req, timeout=45) as r:
        if r.headers.get("Link"):
            sys.exit("Check pagination before continuing")
        return r.read()
tags = json.loads(get("tags/list?n=100"))["tags"]
with open(sys.argv[1], "x") as out:
    for t in sorted(tags):
        print(t, "sha256:"+hashlib.sha256(get("manifests/"+t)).hexdigest(), file=out)
PY
}
snapshot "$audit/before"
for t in 1.6.0 1.6 1; do
  grep -Fx "$t sha256:f1f94e9e0d51b2225a88045b742695635527fc4ed062d7d5ead82ccf09f7d497" "$audit/before"
done
for t in 2.0.0 2.0 2 latest; do
  grep -Fx "$t sha256:831c549773e2acb7be660cfad993fbff10a75a9796c4642eb342bc4bb62f6152" "$audit/before"
done
if grep -Eq '^1\.7(\.0)? ' "$audit/before"; then exit 1; fi
```

## 2. Create and verify the annotated tag, then publish once

```bash
[[ $(git ls-remote origin refs/heads/main | cut -f1) == "$sha" ]]
[[ $(latest) == v2.0.0 ]]
git tag -a "$tag" "$sha" -m 'VaultBridge v1.7.0'
git push origin "refs/tags/$tag:refs/tags/$tag"
verify_tags() {
  git ls-remote --tags origin | sort > "$audit/current"
  grep -Fx "$(git rev-parse "$tag")"$'\t'"refs/tags/$tag" "$audit/current"
  grep -Fx "$sha"$'\t'"refs/tags/$tag^{}" "$audit/current"
  grep -Fv "refs/tags/$tag" "$audit/current" | diff -u "$audit/tags" -
}
verify_tags
git show "$sha:docs/V170_RELEASE_NOTES.md" > "$audit/notes.md"
gh release create "$tag" --verify-tag --latest --title 'VaultBridge v1.7.0' --notes-file "$audit/notes.md"
[[ $(latest) == "$tag" ]]
gh api "$api/releases/tags/$tag" |
  jq -e '.tag_name=="v1.7.0" and .draft==false and .prerelease==false and .published_at!=null and .assets==[]'
gh run list --workflow publish-ghcr.yml --event release --commit "$sha"
```

Use [explicit Latest](https://cli.github.com/manual/gh_release_create).
The higher historical SemVer remains published. Attach no installer. Wait for
the unique release run to appear. Do not dispatch a second build.

## 3. Verify publication before withdrawal

```bash
read -rp 'Release workflow run ID: ' run
[[ $run =~ ^[0-9]+$ ]]
gh run watch "$run" --exit-status
check_run "$run" 'Publish GHCR image' release "$tag" '["Verify release source","Build and publish","Publish stable aliases"]'
gh run view "$run" --log > "$audit/publish.log"
grep -F 'Inspect published manifest' "$audit/publish.log"
read -rp 'Top-level OCI index digest from that step (sha256:...): ' digest
[[ $digest =~ ^sha256:[0-9a-f]{64}$ ]]
grep -F 'Inspect published manifest' "$audit/publish.log" | grep -F "$digest"
{
  grep -Ev '^(1|latest) ' "$audit/before"
  for t in 1.7.0 1.7 1 latest; do echo "$t $digest"; done
} | sort > "$audit/expected"
readback() {
  [[ $(latest) == "$tag" ]]
  verify_tags
  snapshot "$audit/$1"
  sort "$audit/$1" | diff -u "$audit/expected" -
}
readback published
python scripts/verify_release_image.py --image "$image@$digest" --expected-revision "$sha" --expected-version 1.7.0
python scripts/verify_named_image.py --image "$image@$digest" --expected-revision "$sha" --expected-version 1.7.0
python scripts/smoke_mcp_http.py --image "$image@$digest"
```

Record the index, runtime manifest, config, labels, CI and publication jobs and
immutable-image results in the [ledger](RELEASE_CHECKLIST.md). Check migration
and rollback against that image before recommending it. On a partial failure
capture actual pointers and stop for an approved recovery plan. Recovery dispatch
can rebuild an exact tag. Changing GitHub Latest alone does not move GHCR aliases.

## 4. Withdraw only the v2.0.0 recommendation

After all checks, prepend a notice while preserving the original body. Keep
the release published and stable. This [metadata edit](https://docs.github.com/en/rest/releases/releases#update-a-release)
does not fire a new `release.published` event.

```bash
readback checked
gh api "$api/releases/479722251" > "$audit/current.json"
identity='[.id,.tag_name,.name,.draft,.prerelease,.published_at,[.assets[].id]]'
jq -e --slurpfile old "$audit/v2.json" "($identity) == (\$old[0] | $identity) and .body==\$old[0].body" "$audit/current.json"
notice='**Withdrawn from recommended distribution.** Use [VaultBridge v1.7.0](https://github.com/mrtrollex/VaultBridge/releases/tag/v1.7.0) after reviewing its migration instructions. This historical release is retained for recovery. Original notes follow.'
jq --arg n "$notice" '{body:($n+"\n\n"+.body),make_latest:"false"}' "$audit/v2.json" > "$audit/edit.json"
gh api --method PATCH "$api/releases/479722251" --input "$audit/edit.json" --silent
gh api "$api/releases/479722251" |
  jq -e --slurpfile old "$audit/v2.json" --slurpfile edit "$audit/edit.json" \
    "($identity) == (\$old[0] | $identity) and .body==\$edit[0].body"
readback withdrawn
```

Switch current installation links and examples in README, Docker, deployment and
TrueNAS guides, docs index and project status to the verified v1.7.0 release.
Keep dated evidence and historical walkthroughs attributed to their original
versions. Coordinate any separate website update without deploying it here.
Retain all Git history, releases, assets, RCs, exact images and digests.
Keep `1.6` and `1.6.0` pinned, and freeze `2`, `2.0` and `2.0.0` at the
original index. Maintain only the 1.x line on main.
