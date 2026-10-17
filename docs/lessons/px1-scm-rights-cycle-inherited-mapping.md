# Parent prefault and unmap do not retire an inherited mapping's methods

Fork can inherit a VMA's file ownership and operations without copying its page translation. Unmapping the parent or prefaulting its page therefore does not remove the child's future original fault/close callbacks. A retirement argument confined to the creating task misses that retained user. [Analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-inherited-mapping/analysis.md).

## What happened

On 2026-10-10 [b2d1d534](https://github.com/eunomia-bpf/ebpfos/commit/b2d1d5346418e9a6b5c935663c634eded462fd0d), the [prototype](../../experiments/proto/archive/process-versions/scm-rights-cycle-inherited-mapping/README.md) forked after closing every source reader and Unix socket descriptor. Its child closed inherited control/writer descriptors, retaining the reader only through the inherited mapping. Collection released the unmapped peer. Parent unmap removed one of two VMA holders, leaving the reader present and the child able to invoke original fault/close methods. All 32 cases passed; child unmap allowed final reader release with zero mapping holders, and all 64 allocations were freed. [32-row CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-inherited-mapping/measurements.csv).

Four-vCPU/512-MiB KVM ran dirty Linux `7.1.8-00269-gb809cfaaf37b` #63, native C module/static C++17 client, GCC/G++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2. There was no kernel source change, BPF load or replacement. Thirty-two parent mappings and thirty-two inherited mappings gave 64 open/close callbacks; 16 parent prefaults plus 32 child faults gave 48 faults. Every child's first access invoked its original fault method, including all 16 prefaulted-parent cases. [Analysis and actual identity](../../experiments/proto/archive/process-versions/scm-rights-cycle-inherited-mapping/analysis.md).

Parent unmap took 11.230–20.780 µs; the untouched child retained its reader for another 30.137–33.982 ms before access. First fault/layout validation took 9.410–17.700 µs. After an ordered shared-page update all 1,024 payload bytes and both layout fields matched. Child unmap took 26.690–141.360 µs. These are instrumented observations, not guaranteed bounds or isolated method costs. Raw `results/px1-scm-rights-cycle-inherited-mapping-20261010a/` remains compressed and retained; the [analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-inherited-mapping/analysis.md) records outliers and intact rows without parsing repair.

## Root cause

[dup_mmap](../../kernel/mm/mmap.c) duplicates VMA operations and a file reference. [vma_needs_copy](../../kernel/mm/memory.c) can skip page-table copies for this shared read-only file mapping, which has neither an `anon_vma` nor `VM_COPY_ON_FORK`. The child therefore inherits mapping ownership while a later fault reconstructs its translation. [remove_vma](../../kernel/mm/vma.c) closes each VMA before putting its file; parent unmap removes only one owner. [Source explanation](../../experiments/proto/archive/process-versions/scm-rights-cycle-inherited-mapping/analysis.md).

Inference: treating prefault or creator unmap as retirement confuses translation state with retained operations and file ownership. Control/writer descriptors in the parent independently pin native code; callback counters decrement before C return and prove no general frame quiescence. Pipe-ordered updates are not concurrent snapshots or migration. This tests neither arbitrary fork mapping behavior, exec, VMA splitting, writable/private mappings nor actual compiled-code retirement. [Limits](../../experiments/proto/archive/process-versions/scm-rights-cycle-inherited-mapping/analysis.md).

## Options and trade-offs

Tracking only the creating task is simple but misses transferred ownership and future calls. Following file/VMA inheritance costs source ownership/effect analysis and preserves the original method, layout and shared page. Prefaulting saves a parent's later fault here but does not remove a child's callback obligation; eagerly copying translations would change the source policy and still not retire close hooks. Migrating live mappings requires compatible layouts, synchronized page/fault state and all surviving users in the epoch. Those costs and verifier obligations remain unmeasured. The compiled-runtime design must preserve Linux inheritance and enforce function/type safety without charging ordinary calls a diagnostic counter. [Design Safety and per-process kernels](../design.md), [bounded control](../../experiments/proto/archive/process-versions/scm-rights-cycle-inherited-mapping/analysis.md).

## Decision and rule location

Follow inherited mappings, files and future entries beyond the creating task. [Design Safety, type versions and object-bound views](../design.md) owns the obligation; [AGENTS.md](../../AGENTS.md) owns the native-versus-compiled evidence boundary. Parent unmap and queue collection do not rebind child operations. Full compiled ownership/migration remains open; the fixture adds no native coexistence route.

## Notice it early

Fork after closing source descriptors, make the child close unrelated inherited pins, and delay its first access until after parent unmap. Include a prefaulted parent and inspect VMA holders, actual fault-view identity and final release together. Keep page-translation state, object presence and departed frames distinct, as the [analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-inherited-mapping/analysis.md) does.

## Related lessons

[Mapped reader](px1-scm-rights-cycle-mapped-reader.md), [retained reader](px1-scm-rights-cycle-retained-reader.md), [pipe owner across exec](px1-pipe-reader-exec.md), [read-only aliases remain mutable](read-only-alias-not-immutable.md), [switching proof scope](switching-proof-scope.md).
