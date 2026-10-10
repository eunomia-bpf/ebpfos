# Cached compiler bytes lost their executable mode

On October 10, WK's warm build restored the measurement driver with mode
0644. Its SHA256 `846bde61bf0d71b405c78526610470f21ec8cc621ede04823be8c65eccba653f`
matched the completed `001808` driver's bytes, but execution failed with
`Permission denied` in run `034428`. Repeated watcher attempts retained the
same failure. The cache stored bytes and restored them with `write_bytes`,
which does not restore executable permissions.

The repair records each successful output's mode and restores it on reuse.
Earlier `build/*` records came from Clang builds and lack that field; their
outputs restore with executable mode 0755. The actual old driver record was
restored without a compiler call and ran `--help` successfully with identical
bytes and mode 0755. A regression also checks a newly recorded executable's
0750 mode and executes both new and legacy restored outputs.

[Observed failure](../../results/wk-cache-faults-20261010/observation.json.gz),
[actual repair](../../results/wk-cache-faults-20261010/repair-result.json.gz),
[executed source](../../results/wk-cache-faults-20261010/repair.py.gz) and
compressed driver usage retain the evidence. This is host tool execution,
not a Linux entry or admission measurement.

Recompiling every warm build would avoid restoration but repeat work. Saving
output modes adds a small metadata field while retaining content reuse; the
legacy fallback is limited to compiler build records. [Design P9](../design.md)
owns incremental compilation, and [AGENTS.md](../../AGENTS.md) owns honest
execution scope. Compare bytes and actually execute the restored tool when
testing build-cache reuse.
