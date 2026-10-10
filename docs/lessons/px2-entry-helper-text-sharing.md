# One common ELF helper did not share JIT text across loaded entries

A shared ELF subprogram and one data map did not imply shared executable
storage. Stock loading gave each entry its own copy of the common helper,
while callers within one loaded program used one copy.

## What happened

The 2026-10-10 [prototype and analysis](../../experiments/proto/entry-helper-text-sharing/README.md),
[program results](../../experiments/proto/entry-helper-text-sharing/results.csv),
[totals](../../experiments/proto/entry-helper-text-sharing/totals.csv),
[72 checks](../../experiments/proto/entry-helper-text-sharing/checks.csv),
[eight aggregate checks](../../experiments/proto/entry-helper-text-sharing/aggregates.csv)
and [34 loaded functions](../../experiments/proto/entry-helper-text-sharing/functions.csv)
record one-vCPU/4-GiB KVM on unchanged stock Linux 7.1.8 #10, with
Clang/LLVM 18.1.3 O2 native x86/BPF v3. Raw:
`results/proto-entry-helper-text-sharing-20261010/`.

One object defines eight distinct bound-127 recurrences, one effectful
sixteen-step helper and nine entries. The combined entry dispatches to all
recurrences; eight filtered entries each reach one. libbpf loads the object
once with all entries enabled and separate verifier log buffers. Every
program remains loaded during inspection; all use the object's one data
map for checked input updates and output readbacks.

The object loads successfully. All 72 BPF/native batch sums and final fields
match the independent oracle, with unchanged input records. Eight aggregate
checks match the separate sums/final fields to combined. No cycles were
measured. Separate execution reorders intermediate volatile writes, so these
aggregates do not prove that splitting the entry preserves its effects.

ELF symbols show one helper definition. Public loaded metadata and actual
code show nine identical 355-byte helpers at nine non-overlapping addresses.
The combined program's eight recurrences share one copy; every separate
entry has another copy. Common names, BTF and data did not deduplicate JIT
storage between these stock programs.

Combined has 4,389 JIT bytes; eight separate entries total 7,639. The 3,250
extra bytes consist of 2,485 for seven extra helpers and 765 for entries;
recurrence text totals 3,800 in both. Translated slots are 736 versus 1,248.
Reported function bytes exclude allocation padding and metadata.

Combined verification processes 37,007 instructions with 2,407 total states
and peak 232. Each separate entry processes 8,558 with 315 states and peak
66; sums are 68,464/2,520 across eight verifications. Limits remain
1,000,000 per program. Filter and dispatch differences prevent assigning
that work solely to helper duplication. All emitted BPF stack sizes are
zero; machine frames and volatile stores remain.

## Root cause and trade-offs

In this stock path, a loaded program contains its reachable BPF subprogram
closure and receives its own JIT functions. libbpf reuse in one ELF object
does not make those functions one executable instance across programs.
The simultaneous distinct addresses and identical bytes directly establish
the measured duplication without copying, relocating or rewriting JIT code.

Grouping callers within one program amortizes helper text but changes entry
shape and verification work. Separate entry programs duplicate common
reachable text here. Count actual loaded closures before estimating component
memory; data sharing and source-level body reuse are separate facts.
The experiment supplies no cross-program binding implementation, private
code cache, kernel change or universal memory formula.

## Decision and rule location

[Design](../design.md) owns compilation units, component entries and linking;
[AGENTS.md](../../AGENTS.md) owns stock verification and real evidence.
No new rule, WK gain, faithful split transformation or kernel-wide speed
claim follows. Aggregate checks do not prove individual input behavior,
store order, faults or concurrent observers.

## Notice it early

Keep programs alive together, read actual function addresses/lengths, compare
helper bytes directly, and report per-entry text with all reachable callees.
Do not infer executable sharing from one ELF symbol or a shared map.

## Related lessons

[Reuse within a loaded program](px2-loop-shared-body-reuse.md),
[loaded subprogram boundaries](loaded-subprogram-partition.md),
[store events versus final values](store-event-versus-final-value.md),
[performance attribution](performance-attribution.md).
