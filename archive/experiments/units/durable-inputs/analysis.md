# Durable compiler inputs (AUDIT-009)

Question: does scratch cleanup invalidate a source unit retained for later
preparation or a backend retry?

Setup: the existing `whole-kernel compile-source` command and LLVM 18 compile
the focused configured-source fixture. Extraction uses disposable scratch;
`source.bc`, lowered IR and objects belong to the caller's durable output
directory. Production IMAGE and MEASURE outputs are under `/workspaces`.
The KVM controls use the prepared dynamic-callee guest image, the production
BPF backend and the current production AOT exporter. Raw output is under
`results/units-20261031/`.

| Check | Result |
|---|---|
| Focused source/cache/export tests | 21 pass |
| Delete all extraction scratch, verify retained source and retry backend | Pass |
| Earlier hard-linked input survives atomic source replacement | Pass |
| Assembly, static and per-CPU sample instruction equality; native bit-count KVM comparison | Pass |
| AOT cold/warm KVM export, including reordered plan and preserved verdict logs | Pass |

The source driver now copies each completed extraction atomically into its
requested output directory before compilation. It leaves no source symlink
into scratch. Atomic replacement preserves earlier hard-linked preparation
inputs. The existing source/cache test removes every extraction directory and
then verifies the retained IR and repeats backend emission successfully.

Limits: the caller must retain its output directory under `/workspaces` when
it will reuse the results; the command documents this without refusing a
scratch diagnostic run. Cache blobs and disposable intermediate extraction
remain regenerable node scratch. The broader UNITS rung compilation and
cross-rung reuse milestone is still running and is not established here.

Conclusion: AUDIT-009 is fixed. Removing extraction scratch no longer
invalidates a source unit kept in the durable compilation output directory.
