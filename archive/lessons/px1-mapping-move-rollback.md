# Source rollback did not restore the previous fixed destination

Restoring a failed operation's primary object does not establish that every earlier effect on another object was reversed. Fixed-destination removal has a separate owner and can survive a later driver error. [Actual Linux behavior](../../experiments/proto/archive/process-versions/mapping-move-rollback/analysis.md).

## What happened

On 2026-10-10 [0f3c9834](https://github.com/eunomia-bpf/ebpfos/commit/0f3c9834b47b63ea773b3395156099abd72aed45) publishes 32 four-vCPU/512-MiB KVM cases on dirty native Linux 7.1.8 #63, GCC/G++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2. Only the native module/static C++17 client run; stock BPF admission is untested. [Analysis and matrix](../../experiments/proto/archive/process-versions/mapping-move-rollback/analysis.md).

The [native KVM prototype](../../experiments/proto/archive/process-versions/mapping-move-rollback/README.md)
returns EIO from an original driver's mremap callback after Linux has moved
page tables. All 32 cases restore the original source mapping, fields and
payload, including warm translations without additional faults. The temporary
destination VMA closes. But all 16 previously occupied fixed destinations
lose their earlier mapping and release its reader. mincore then reports
ENOMEM there. This holds for ordinary and MREMAP_DONTUNMAP moves.

## Root cause

The trap is treating a returned error and intact primary object as evidence
that every earlier effect was reversed. Linux restored the source but did
not restore another owner's displaced mapping. A replacement transaction
needs to account for each affected object and external registration before
claiming that a failure leaves the old version intact. Restoring one set of
page tables does not supply an inverse for previous destination removal.
This does not accuse Linux of breaking a complete-rollback guarantee;
it exposes the narrower behavior of this syscall for compiler/runtime design.

Local [`kernel/mm/mremap.c`](../../kernel/mm/mremap.c) removes the fixed
destination in `mremap_to` before `copy_vma_and_data` copies the source VMA,
moves translations and calls the driver. On callback error, translations
move back and the temporary VMA is removed. No path in that recovery
recreates the previous destination. DONTUNMAP completion applies only to
success. [`kernel/mm/vma.c`](../../kernel/mm/vma.c) opens copied original
VMA state with a file reference and closes it before file release, matching
the observed temporary source-derived owner and displaced-reader release.

## Options and trade-offs

Treating EIO as complete rollback is cheap and contradicted by all sixteen displaced destinations. Retaining Linux's actual source restoration plus destination removal preserves syscall behavior, but a component transaction must account for that effect before promising old-state restoration. Staging changes in owned unused ranges can avoid this particular displacement at reservation/copy effort; it does not prove arbitrary callback inverses. Recreating displaced objects needs references, original methods, compatible layouts and quiescence, and may not be an inverse for observers that saw removal. No transaction, BPF acceptance or rollback performance bound was measured. [Design Safety/P4/P5/P6](../../docs/design.md), [source sequence and exclusions](../../experiments/proto/archive/process-versions/mapping-move-rollback/analysis.md).

The [analysis](../../experiments/proto/archive/process-versions/mapping-move-rollback/analysis.md) and
[32-row CSV](../../experiments/proto/archive/process-versions/mapping-move-rollback/measurements.csv)
cite retained compressed raw at `results/px1-mapping-move-rollback-20261010a/`.
Failed moves take 4.480–20.720 µs. All 3,072 updated source bytes match; all
64 objects and 192 pages are freed, with 80 opens/closes balanced and 32
recorded callback errors. Timings include scheduling and validation and are
not bounds. The callback performs no additional side effect beyond recording
its failure; arbitrary callback cleanup remains untested. Companion writers
and the control file independently pin native code. No eBPF replacement,
transaction implementation or frame quiescence was tested. LS owns the index.

## Decision and rule location

[Design Safety](../../docs/design.md) owns abstract-state preservation and reversal before epoch commit; its requirement is stronger than this syscall's recorded error recovery. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns evidence scope. The lesson establishes no broken Linux rollback promise or completed replacement protocol. Fourteen repeated unload-summary CSV fields represent one run. [Analysis](../../experiments/proto/archive/process-versions/mapping-move-rollback/analysis.md).

## Notice it early

Track the primary source, displaced destination and temporary copy independently. Observe original field/payload/fault behavior and actual reader release after the error; do not infer restoration from a return code alone. These are the recorded control's distinctions. [Ordinary/DONTUNMAP and occupied/unused destination cases](../../experiments/proto/archive/process-versions/mapping-move-rollback/analysis.md).

## Related lessons

[Retained-source owners](px1-mapping-dontunmap-owners.md), [failed callback work](delayed-work-and-queue-retirement.md#px1-mapping-failed-work), [effect inverses](switching-rollback-state.md), [requeue is not an inverse](futex-address-and-wait-state.md#px1-futex-requeue-not-inverse).
