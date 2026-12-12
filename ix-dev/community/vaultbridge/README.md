# Community App preparation

Local candidate based on truenas/apps ca83c6a5a95b0825d1431d02cde121bfaedeb645,
package 1.0.16 and library 2.3.22. The upstream image pin remains at 1.6.0.
These templates prepare a future package. Do not install them as a v2 image.

See [deployment and migration](../../../docs/VB161F_DEPLOYMENT.md) for additional
storage, proxy trust, operator verification and continuity requirements. Test with
`python -m pytest tests/test_truenas_package.py`. This checks local rendering and
managed import only.

The fresh form defaults to watching. Apply `migrations/preserve_watcher` to saved
values before schema defaults. A missing historical value remains disabled and saved
booleans are preserved. The 1.0.17 migration target is a local preparation boundary.
Verify the actual version bounds and executable migration packaging before submission.
