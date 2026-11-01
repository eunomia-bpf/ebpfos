# Constant-pool input compatibility on the rung path

**Question.** Can the production object-path sidecar map and the prepared
entry-label map both reach AOT export without losing constant data?

**Setup.** The input formats come from the existing `prepare_image_inputs`
and `prepare` producers. Production rung recipes retain `prepared/pools.json`
with object-path keys; `prepared/export/pools.json` uses entry labels. The
label-only API introduced in `99c86c5aac` silently discarded the former and
removed the `source_files` argument still used by the source KVM helper.
The repair keeps the label representation for positional batch selection,
normalizes object-path maps once before that selection, and restores the
existing helper call. Per-entry label maps stay distinct when entries reuse
one object. No compiler or verifier decision changes.

The focused execution check uses the unchanged rung 1 native32 image,
IMAGE's retained exporter and LLVM BPF backend named in [config.json](config.json).
It selects a compiled source body with an immutable table, exports it through
the real verifier/JIT, links the result, removes compiler scratch, and compares
all of its test inputs with native execution. The final-manifest publication
repair from `a2f5c02d08` is preserved.

| Check | Result | Raw output |
|---|---|---|
| Actual-source host preparation, object and label maps, selection/rebasing | Pass, 2.00 s in serialized run | `results/test-20261101T000343Z/host.xml` |
| Export CLI and final-link/publication host checks | Pass, 15.44 s | `results/test-20261101T000343Z/diagnostics/pool-host-export-diagnostic.log` |
| Native32 source constant export/link/execution | Pass, 35.11 s including pytest collection | `results/test-20261101T000343Z/pools/source-constant-pool/` |

**Limits.** This is a focused data-retention check on the rung A/B path.
The complete rung export is IMAGE's active continuation; its compiled source
is retained and is not replayed here. No complete-rung load or AOT boot is
claimed, and no unit cleanup or speedup is claimed.

**Conclusion.** Both sidecar formats and the existing subset helper work.
The real KVM export, link and execution check passes on native32. The serialized
run tested `f6a3ba4677` plus this compatibility patch, started at 00:15:38 UTC
and finished at 00:16:16 UTC on November 1. Its central log and exit 0 are
`/workspaces/.agent-state/full-test/20261101T000343Z.{log,rc}`. Rung 1 remains
incomplete until its full export and AOT/native boot comparison finish.
