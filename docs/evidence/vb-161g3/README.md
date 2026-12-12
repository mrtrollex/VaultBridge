# VB-161G3 TrueNAS ZFS container lifecycle

**Owner verdict — PASS.** The owner supplied these observations from TrueNAS
25.10.8, OpenZFS 2.3.9-1 and Docker Engine 28.3.1 using classic overlay2 on ZFS
(linux/amd64). Both host dataset preflights, manifest and probe checksums,
image provenance and ordered layer verification passed. This record transcribes
the owner's result. It does not represent a second appliance run.

## Observations

| Phase | Vault mount ID | Data mount ID |
| --- | ---: | ---: |
| Initial startup | 2148021216 | 2148021217 |
| Container restart | 2148021418 | 2148021419 |
| Container recreation | 2148021679 | 2148021680 |

Both complete identities were identical in all three observations.

- Vault `["linux-zfs", "00751828837f8aca", 34, 1791631115, 641710624]`
- Data `["linux-zfs", "00a1cac370bd23fc", 34, 1791633611, 179101040]`

The datasets remained distinct even with inode 34 on both. Mount IDs changed
at each transition. This closes the ZFS container-lifecycle release blocker
for the [RC2 disposable probe](../../V200_RC2.md).

## Failure history and image identity

Published RC1 passed G2 but failed TrueNAS storage preflight. The filesystem
UUID ioctl returned ENOTTY and the mount-bound identity changed on restart.
RC2 uses descriptor-based ZFS evidence when a usable UUID is unavailable.

The first RC2 owner attempt stopped before container creation. The probe
expected the containerd OCI index ID. Classic Docker reported the configuration
ID referenced by the index's linux/amd64 manifest. The authenticated archive
established the following chain. The corrected probe checks the selected
immutable ID, platform, source label and ten ordered root filesystem DiffIDs.

| Artifact | SHA-256 |
| --- | --- |
| Owner manifest | `62186ba9cc0d524c1d1b785685b35ab3b67314e00349896c64c4a9bd4a36cdcc` |
| LF probe | `76b5211353d9d1ac2c5d2e696720efd0843640f5bcaae30edfc9f204c163a703` |
| Image tar | `8d4b5e0b3db471fa1c90e2f1bb338649cb17f445e9efbb8ca88fd2f71e65f9cf` |
| OCI index | `e413a848f94036aafc7fa3ccb6544145386f47b30035a88a7e41a4048d61a415` |
| Linux/amd64 manifest | `ee90db5b5543e66de53a660211949ced57e466055d989ec043ac71603f3913d0` |
| Verified TrueNAS configuration | `13272d0bce6975831f276a9dd3b8310313059bd6e619aa5bb6f516612500b363` |
| Original source fingerprint | `bc0367d0bd1c112819665fce749219faa7e5e1f0db76de58e27f6adb7e739d8d` |

The fingerprint identifies the original managed candidate at base HEAD
`b21fea9ac39f9643aa2566be3354ecfac9077f59` plus its recorded changes.
The retained source snapshot reproduced the manifest's source identity.
Only the qualification script, its test and documentation changed afterward.
The production files and image tar remain byte-identical. The original managed
result applies to that snapshot. The owner manifest authenticates the pre-run
instructions archived with the probe, which predate this report.

## Remaining gates

The probe ran disposable storage checks only. Service readiness, protected
reads and [installed qualification](../../V200_RC1.md#remaining-release-gates)
remain separate. Custom App and Community App lifecycle, upgrade and rollback
remain outstanding. Appliance reboot is unauthorized and pool import is untested.
Distribution requires separate approval. Stable promotion remains gated on
downstream migration, rollback and catalog coordination.
