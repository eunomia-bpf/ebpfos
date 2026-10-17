# Short-copy progress can differ from bytes already stored

A native short-copy count does not fully describe destination history under concurrent unmap and retry. Earlier stores can survive beyond the reported progress, or the ordinary copy API can erase them through zero padding. The [short-copy analysis](../../experiments/proto/archive/process-versions/mapping-copy-short/analysis.md) requires actual bytes, returned progress and padding policy to remain separate when reasoning about restart or rollback.

## What happened

On 2026-10-10, [6c133619](https://github.com/eunomia-bpf/ebpfos/commit/6c133619ed4c3cb4eedd7ef5390084a587cdf3c7) published the following native KVM control.

Learned in PX1's [mapping-copy-short prototype](../../experiments/proto/archive/process-versions/mapping-copy-short/README.md).
The [analysis](../../experiments/proto/archive/process-versions/mapping-copy-short/analysis.md) cites
`results/px1-mapping-copy-short-20261010a/` and an adjacent 32-row,
31,574-byte CSV with complete blocked/final destination bytes. This is native
Linux behavior, not a compiler fix or BPF admission result.

In 32 KVM cases an original page-one fault pinned its file, dropped mmap's
read lock and slept. Main removed the whole source mapping, recorded the
blocked destination and installed no replacement. After the callback returned
VM_FAULT_RETRY, both copy_from_user and __copy_from_user returned short counts.
For destination offset d modulo eight and original prefix p=8 or 32, both
reported 64+d uncopied bytes and p−d bytes of progress.

All p=8 blocked buffers already held eight original bytes. copy_from_user
retained p−d and zeroed the rest, overwriting d earlier original stores in
unaligned cases. __copy_from_user left the buffer unchanged, retaining all
eight original bytes even when its reported progress was only one through
seven. Seven cases retained 28 total bytes beyond reported progress. With
p=32, the blocked buffer held 32−d original bytes; ordinary copies zeroed the
untouched remainder and underscored copies left it sentinel. All outside-
range guards stayed intact, and 32 objects, 96 pages and 32 pins were released.

The generic raw-copy header comment describes an unmodified tail after its
returned prefix. This whole-source-unmap race on the existing native image
records earlier original writes surviving in that region for underscored
copies; preserve the measured discrepancy rather than filling expected
bytes from the comment. These are bounded observations, not a universal
API guarantee or a diagnosis that every kernel needs a change.

The [analysis](../../experiments/proto/archive/process-versions/mapping-copy-short/analysis.md) identifies native Linux 7.1.8 #63, GCC/g++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2, four requested vCPUs and 512 MiB. Three exact serial interruptions are repaired only in a parsing view, with raw preserved. The longest full UNMAP ioctl, 84.008710 ms, includes callback-entry waiting; the actual native unmap body spans 6.46–345.88 µs. Repeated `run_*` columns describe one unload summary. These are instrumented native observations, not API cost comparisons or compiler execution.

## Root cause

Guest ERMS/FSRM features were absent. The native word-copy path's initial
store and destination realignment can overlap earlier stores; a later fault
can report a remaining count that includes already touched destination bytes.
Ordinary copy padding uses that count and can erase them. This explanation
is supported by source/disassembly and byte observations, not a trace of
faulting registers or a rule for other CPUs and lengths.

## Options and trade-offs

- **Infer destination bytes from the returned prefix count:** cheap, but misses the 28 bytes retained beyond reported progress across seven underscored-copy cases. The [CSV](../../experiments/proto/archive/process-versions/mapping-copy-short/measurements.csv) rejects that oracle for this race.
- **Normalize both APIs to one error and buffer policy:** simpler interface, but discards uncopied-byte counts and the observable zero-padding difference. It changes the Linux operation; stock acceptance or a matching ioctl return cannot justify it under [design P4](../design.md#required-properties).
- **Retain source API, returned count and complete destination state:** preserves the measured behavior and gives restart/rollback analysis the necessary observations. It costs detailed evidence and compiler/state reasoning; the prototype establishes neither generic admission nor execution speed. Whole-copy replay or rollback still needs its own semantics argument, as [design safety](../design.md#safety) requires.

## Decision and rule location

For component waits, restart and rollback, preserve bytes, returned progress
and zero-padding policy as separate state. Neither an EFAULT conversion nor
an assumed immutable stored prefix captures these outcomes. A fixture ioctl
returning zero only confirms collection here; every studied native copy was
short. File pins kept the entered callback available but did not preserve
its mapping. Native writers independently retained code/data; actual code
retirement and entry-level replay were not tested.

The source padding policies remain in Linux's uaccess implementation, inspected by the [analysis](../../experiments/proto/archive/process-versions/mapping-copy-short/analysis.md); [design.md](../design.md#what-is-proven-and-how) owns faithful lowering, and [AGENTS.md](../../AGENTS.md) owns honest execution evidence. No product rewrite or universal API correction follows from this bounded discrepancy.

## Notice it early

Keep a pre-call sentinel, a blocked snapshot and a final full buffer alongside the native returned count. Distinguish the fixture ioctl's collection success from the studied copy result, and test both padding policies under the same unmap protocol. These proposed checks follow the [actual matrix](../../experiments/proto/archive/process-versions/mapping-copy-short/analysis.md), not a promise about arbitrary concurrent copies.

## Related lessons

[Destination alignment](px1-mapping-copy-alignment.md), [retry copies](px1-mapping-retry-copy.md), [user-copy partial prefixes](user-copy-partial-prefix.md), [nofault prefix erasure](kernel-nofault-copy-prefix.md), and [whole-entry replay](px1-entry-restart-partial-effects.md).
