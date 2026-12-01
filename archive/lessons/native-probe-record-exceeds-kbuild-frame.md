# A native probe's snapshot record exceeded the configured frame limit

The first [pipe growth/restore attempt](../../experiments/proto/archive/process-versions/pipe-growth-restore/analysis.md)
failed its native module build before any guest ran. Kbuild reported a
2,280-byte `control_ioctl` frame, larger than 2,048 bytes, under
`-Werror=frame-larger-than=`. The local input record held seven pipe snapshots.
Raw: `results/px1-pipe-growth-restore-20261010a/`; the original module/Makefile,
actual diagnostic and build failure metadata are retained, with the failure
in the adjacent CSV. This is a native C frame diagnostic, not a stock BPF
stack rejection or an executed kernel failure.

The repair moves that private input record to static storage under the
existing `control_lock`. Copying, validation and use occur while that mutex
is held. The frame threshold and compiler warnings stay unchanged. The next
module build passes; its guest separately times out on writer ownership.
After that independent repair, the third attempt passes all 36 native cases.
Do not combine a successful build with a later failed guest into execution
credit.

A static buffer avoids stack growth cheaply but needs serialization and
proper initialization; it is inappropriate for independent concurrent or
recursive calls without additional ownership. Allocating per call preserves
separate ownership at allocation/error-handling cost. A smaller input-only
record could also avoid copying result snapshots at ABI/refactoring cost.
Raising the frame limit would hide this probe's storage mistake. These are
private observation-code choices, not a product runtime storage policy or
permission to raise verifier budgets.

Inspect frame diagnostics when adding snapshots to native probes. Native
kernel frame limits, [native process stack exhaustion](native-benchmark-stack-exhaustion.md)
and BPF stack rules are different failure domains. [CONTRIBUTING.md](../../CONTRIBUTING.md)
owns honest build/execution scope; [design measurement](../../docs/design.md) keeps
native diagnostics separate from compiled admission and runtime results.

X4 encountered the same Kbuild frame limit inside the verifier: by-value liveness masks for the configured large BPF stack produced a 2680-byte native frame at the 2048-byte warning limit. Computing each mask word as `(union(successors) & ~must_write) | may_read` avoids the large temporaries without changing the data-flow equation or raising FRAME_WARN. A real KVM program retains a 4096-byte caller frame across a checked global return and executes to its expected result. Raw failed builds and the repaired run are in `results/u-x4-results/`; [configuration and results](../../experiments/u-verifier/x4-readonly-results/config.json).
