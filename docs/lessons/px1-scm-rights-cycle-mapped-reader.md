# A mapping retains future methods after file descriptors disappear

A retained mapping owns a file and its future fault/close methods even when no descriptor or ordinary read remains. Looking only for entered calls or queued owners can miss code that will run later. Untouched pages expose that dependency; keeping a prefaulted page readable alone would not. [Analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapped-reader/analysis.md).

## What happened

On 2026-10-10 [e05343a4](https://github.com/eunomia-bpf/ebpfos/commit/e05343a422deaa4947dc4372287d2c44c5be039a) published the [prototype](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapped-reader/README.md) and [32-case CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapped-reader/measurements.csv). One native reader had a shared, read-only mapping before all reader descriptors and external socket roots closed. Four-vCPU/512-MiB KVM ran dirty Linux `7.1.8-00269-gb809cfaaf37b` #63, native C module/static C++17 client, GCC/G++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2. There was no kernel source change, BPF load or replacement. [Complete analysis and identity](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapped-reader/analysis.md).

Collection released the unmapped peer within 1.409–12.734 ms of request start while the mapped reader remained present. All 16 untouched mappings invoked original ring/linear fault methods afterwards under the opposite task creation selector; the 16 prefaulted controls needed no second fault. All 1,024 updated payload bytes, original magic and view fields matched. A 30.095–34.480 ms hold preserved them. Unmap took 29.200–133.700 µs, closing the VMA before clean final reader release; all 64 objects were freed. These instrumented times include scheduling and syscalls, rather than guaranteed bounds or isolated method costs. Raw: `results/px1-scm-rights-cycle-mapped-reader-20261010a/`, compressed and retained. The [analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapped-reader/analysis.md) records all outliers, a pre-module watchdog diagnostic and intact rows without parsing repair.

## Root cause

The VMA owns a referenced file and retains its operations; descriptor and queue removal do not remove it. The source attaches the file at mapping creation, invokes the retained fault method at first access, and closes the VMA before putting the file on removal. The collector traces socket edges; the non-socket mapping does not root that socket cycle. These are separate ownership graphs, not a collector failure. [Source explanation](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapped-reader/analysis.md), [mm/vma.c](../../kernel/mm/vma.c), [mm/memory.c](../../kernel/mm/memory.c), [net/unix/garbage.c](../../kernel/net/unix/garbage.c).

The application mapping is read-only but observes kernel-writer updates; permission does not imply immutable bytes. No concurrent snapshot, migration or replacement is tested. Native controls/writers independently pin module code; VMA counters decrement before callback return and establish no general frame quiescence. [Analysis and limits](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapped-reader/analysis.md).

## Options and trade-offs

Waiting only for descriptors and read-body quiescence is cheap but misses future VMA callbacks. Following source mapping/file ownership costs type and effect analysis and preserves original methods and layout until their final use. Prefaulting is a diagnostic contrast, not a lifetime proof. Rebasing an existing VMA to replacement methods would require compatible live layout, page ownership and synchronized fault/close behavior; this test proves none of those. The design's ordinary calls pay no counter for switching, while retirement needs full ownership and grace-period reasoning. This native fixture supplies no verifier result or measured cost for a compiled runtime. [Design Safety and per-process objects](../design.md), [control limits](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapped-reader/analysis.md).

## Decision and rule location

Effect ownership must include retained mapping hooks and their data. Removing queued references neither removes the VMA nor rebinds its methods. [Design Safety, type versions and per-process objects](../design.md) owns that obligation; [AGENTS.md](../../AGENTS.md) keeps native diagnostic results separate from compiled execution. This identifies a passive owner with no ordinary read-body entry, not a new native takeover route. Compiling and safely replacing the complete source closure remains open.

## Notice it early

Audit VMA operations and their file references beside descriptors and entered calls. Pair untouched and prefaulted pages, remove queued/external owners, then require a later access to identify the original method before final unmap. Keep fault callbacks separate from ordinary reads and callback counters separate from frame quiescence, as the [analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapped-reader/analysis.md) does.

## Related lessons

[Retained reader](px1-scm-rights-cycle-retained-reader.md), [several entered readers](px1-scm-rights-cycle-two-readers.md), [inherited mapping](px1-scm-rights-cycle-inherited-mapping.md), [read-only aliases remain mutable](read-only-alias-not-immutable.md), [switching proof scope](switching-proof-scope.md).
