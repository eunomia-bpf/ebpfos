# The static-library target omitted changed source dependencies

A runner can link an existing library archive even after its source has changed when the build graph omits those dependencies. A successful link can then execute old behavior.

## What happened

The June 13 [provenance implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-13-phase1-provenance-artifacts.md) changed libbpf probing to set the required expected attach type and made libbpf.a depend on modified libbpf sources, explicitly to avoid stale links after tool changes. The associated modified-kernel validation was `results/phase1/20260613T182237Z-e34d8cfa/`. The report records the dependency repair but does not supply a separately named failed stale-link run. The related [watcher omission](compiler-watcher-input-omission.md) later shows the same input-coverage principle at rebuild scheduling.

The August 7 [Bazel re-entry implementation](https://github.com/eunomia-bpf/ebpfos/blob/6700791b/docs/tmp/2026-08-07-build-action-rq2-reentry-implementation.md) found the same missing producer edge for a different generated input: W3 read KERNEL_COMMIT_FILE without depending on kernel-provenance. Review identified that a fresh tree could fail and stale state could name the wrong kernel. Both entrypoints gained the explicit dependency; host dependency review passed, without a separately observed wrong-kernel guest claim. This extends the build-graph lesson beyond library archives: each generated input must depend on its real producer.

## Root cause

The source files being changed were not fully represented as prerequisites of the reusable archive. A stale behavior consequence is the report’s identified hazard; no particular prior stale executable is reconstructed here.

## Options and trade-offs

Adding actual source prerequisites is a small repair that preserves compilation inputs and archive reuse. An unconditional clean rebuild avoids stale products but costs CPU/disk and can disturb concurrent work. Hashing every repository file also rebuilds on unrelated prose; deriving dependencies from the actual build is more precise with some orchestration effort. Correct rebuilding supports matching Linux/compiler evidence but does not itself establish stock admission or performance.

## Decision and rule location

The historical archive dependency graph was repaired. [AGENTS.md Git workflow](../../AGENTS.md) protects shared outputs; [design Measurement](../../docs/design.md) owns matching compiler inputs and reuse.

## Notice it early

Change a real library source and inspect whether its archive and consuming runner rebuild. Compare the build graph with actual compiled inputs before trusting an existing archive’s filename.
