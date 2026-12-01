# Unmapping a remembered source address can leave moved methods alive

An inverse that remembers only the address returned by mmap can successfully unmap a hole after mremap while the moved mapping still owns its file and callbacks. Syscall success at the stale address is therefore no evidence that the original effect or methods have retired. [Measured source/destination ownership](../../experiments/proto/archive/process-versions/mapping-move-owners/analysis.md).

## What happened

On 2026-10-10 [937b937b](https://github.com/eunomia-bpf/ebpfos/commit/937b937bfd955a26c47e477fe38da7cdc49b3871) publishes the 32-case native C-module/static C++17-client control. Four-vCPU/512-MiB KVM runs dirty native Linux `7.1.8 #63`; GCC/G++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2 are recorded. [Full identities and matrix](../../experiments/proto/archive/process-versions/mapping-move-owners/analysis.md).

The [native KVM prototype](../../experiments/proto/archive/process-versions/mapping-move-owners/README.md)
closes a reader descriptor, then moves its three-page file mapping or one
selected page. All 32 cases preserve the original reader, methods and page
offsets. Whole, edge-page and middle-page moves leave one, two and three VMA
holders. The vacated range fails mincore with ENOMEM, but munmap on that same
old address returns success without removing any owner or calling another
close hook. Source-remnant cleanup still leaves the destination owner until
its final unmap.

## Root cause

The trap is retaining an inverse that names only the address originally
returned by mmap. After mremap that address can be a hole, and a successful
unmap can remove nothing. An effect ledger must follow the relocated VMA
and any split remnants, their files and original methods. Removing source
addresses or observing a source close callback does not retire the destination.

[`copy_vma_and_data` in `kernel/mm/mremap.c`](../../kernel/mm/mremap.c)
computes the copied range's page offset and moves page tables before source
removal. [`copy_vma` in `kernel/mm/vma.c`](../../kernel/mm/vma.c) copies original
operations/private data and references the retained file; the new open hook
balances later closes. In that source, `do_vmi_munmap` permits success for
an empty range. All untouched controls later fault through original methods
with correct ordinals, including nonzero moved offsets. Warm controls need
no new fault, but still retain the original close callback.

## Options and trade-offs

Remembering the initial address is cheap but misses relocation and split remnants. Tracking the actual VMA/file/method ownership through source operations costs compiler/runtime effect analysis and preserves Linux offsets, page identity and callbacks. Forbidding mremap would simplify bookkeeping by changing the Linux interface. Draining all mappings before replacement avoids migration complexity at disruption cost; compatible in-place migration instead needs type epochs, all live users and callback/frame quiescence. None is demonstrated by this fixture. No stock admission or replacement cost follows from native syscall timings. [Design Safety and object-selected views](../../docs/design.md), [control limits](../../experiments/proto/archive/process-versions/mapping-move-owners/analysis.md).

## Decision and rule location

Effect removal must follow the relocated owner, not only an original numeric address or one successful close/unmap. [Design Safety](../../docs/design.md) owns the effect ledger and retirement protocol; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns source fidelity and evidence. This is an observed obligation, not an implemented compiled ledger.

## Notice it early

Test whole, edge and middle moves with untouched and prefaulted pages. Confirm the vacated range is a hole, then inspect owner/callback counts after stale-source unmap, source-remnant cleanup and destination unmap. Keep a successful empty-range syscall distinct from a removed owner. [32-case extract](../../experiments/proto/archive/process-versions/mapping-move-owners/measurements.csv).

The [analysis](../../experiments/proto/archive/process-versions/mapping-move-owners/analysis.md) and
[32-row CSV](../../experiments/proto/archive/process-versions/mapping-move-owners/measurements.csv)
cite retained compressed raw at `results/px1-mapping-move-owners-20261010a/`.
Moves take 6.650–158.320 µs, ineffective stale-source unmaps 0.410–1.860 µs
and final destination unmaps 8.640–82.480 µs. All 3,072 updated bytes and
layout/ordinal fields match; all 32 objects and 96 pages are freed. Three
exact serial-message splits are joined only in the parsing view; raw retains
the device, watchdog and stack-depth diagnostics. These instrumented times
include scheduling/syscalls and are not guaranteed bounds. Control and writer
files independently pin native module code. This is no eBPF replacement or
frame-quiescence proof and tests neither resizing nor MREMAP_DONTUNMAP.

## Related lessons

[Mapping splits](px1-mapping-split-owners.md), [retained source after DONTUNMAP](px1-mapping-dontunmap-owners.md), [exec outcomes](scm-rights-lifetimes.md#px1-scm-rights-cycle-mapping-exec), [guest output attribution](interleaved-serial-records.md).
