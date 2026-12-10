# VB-161B model cache fallback follow-up

The remaining HIGH finding concerned a preferred cache whose metadata was readable but whose preparation or
write probe raised `PermissionError`. Both cases reproduced on Windows and native WSL. The preferred cache
was selected before the failed step, and the shared embedding backend never initialized.

The selector now checks the storage binding, prepares the directory under its existing identity guard, and
verifies writable access before returning a candidate. If any of those steps fails with an availability error,
selection continues to the next verified candidate. The selected guard also applies to the backend's lazy
model access.

The focused tests cover metadata denial, directory preparation denial, and write-probe denial after successful
metadata reads. They verify initialization and embedding through the secondary cache and a single attempt at the
denied write operation during the serving generation. Reproduce the focused qualification with
`python -m tests.vb161b_qualification --cache-remediation --output <record.json>`. On WSL, set `--scratch`
to a directory on native Linux storage. [Windows record](cache-remediation-windows.json)
[Native WSL record](cache-remediation-wsl.json)
