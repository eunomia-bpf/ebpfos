# proto-refcount-source-20261014-preflight.tar.gz

Recorded 2026-10-10 from `results/proto-refcount-source-20261014-preflight.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/uprobe-attempt-outlining/README.md](../../../experiments/proto/archive/native-abi/uprobe-attempt-outlining/README.md):

> Use the complete selected canonical Linux LLVM body, retained as
> `results/proto-refcount-source-20261014-preflight/try_get_uprobe.bc.gz`.
> The source is `kernel/kernel/events/uprobes.c`; its inlined reference helper
> retains a volatile initial read, actual LOCK CMPXCHG32 and conditional
> volatile saturation store. C++ shape.cpp performs all IR changes;
> control.cpp uses libbpf's C API. Python orchestrates and reports.
> Canonical IR, BTF and images stay in place; no product code changes.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 8 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-refcount-source-20261014-preflight.tar.gz.001.csv](proto-refcount-source-20261014-preflight.tar.gz.001.csv).
