# A successful XSAVEC did not initialize its whole save image

A save mask describes requested processor state. It does not establish that
all bytes of a destination are initialized, even after a successful full-mask
save. Payload belonging to initial state can retain previous memory contents.

## What happened

On 2026-10-10 [b280f816](https://github.com/eunomia-bpf/ebpfos/commit/b280f816e58eb95aa6249a16b70888da6ad52a68)
published the control below. GCC first rejected adjacent cleanup statements
under `-Werror=misleading-indentation`; no guest ran for that attempt. Splitting
those statements allowed the measured run. Both attempts remain in the
[analysis and 327-row CSV](../../experiments/proto/archive/native-abi/xsavec-initial-bytes/analysis.md);
the fix supplies no new instruction semantics.

The [native control](../../experiments/proto/archive/native-abi/xsavec-initial-bytes/README.md)
paired 320 XSAVE64/XSAVEC64 operations in one four-vCPU AMD/KVM guest. Its
[analysis and adjacent CSV](../../experiments/proto/archive/native-abi/xsavec-initial-bytes/analysis.md)
cite `results/px3-xsavec-initial-bytes-20261010-01/` (rejected host build) and
`results/px3-xsavec-initial-bytes-20261010-02/` (real guest). Four prepared states,
five masks, two buffer fillers and eight trials produced 640 successful
studied saves, with zero state/register/flag/context check failures.

All 80 initial-state compacted saves changed only the first 16 header bytes,
including all 16 full-mask saves. Their legacy/AVX payload retained the filler.
Across all states, 160 compacted saves changed only those header bytes. All
144 selected-but-initial AVX saves retained its 256 payload bytes. Changing
only MXCSR forced SSE present and saved its zero vector payload in 48
SSE-selected cases. AVX-only compacted saves retained destination MXCSR while
standard saves stored it. Both opcodes left all 48 reserved header bytes
untouched in every save. Diagnostic canary images were never restored; valid
original FPU state was restored inside assembly before ordinary C resumed.

## Root cause

Intel documents XSAVEC's initial-state optimization, replacement of the two
header words, nondefault-MXCSR SSE exception and different MXCSR selection.
Initial-state tracking can differ by implementation, so this guest's absent
bits are an observation rather than a universal CPU prediction.
[Intel SDM volume 1, §13.10](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf)

## Options and trade-offs

The compiler must preserve the distinction between an image's state meaning
and the initialization of memory bytes. Treating a successful save as writing
all allocated bytes would give later ordinary reads or publication an
incorrect initialization argument. Zeroing selected absent payload would also
change the instruction's measured memory effects; this prototype added no
such rewrite or product rule. Two fillers expose retained bytes, while
changed-byte counts cannot reveal writes that reproduce the filler. Reserved
header preparation remains a separate obligation for valid restore inputs.

The experiment used fully mapped, aligned task-side buffers with native FPU
ownership. It did not test faults, interrupt-side ownership, larger layouts,
stock BPF admission or bootstrap. The 360 ns median was for the entire paired
setup/save/restore window, not an isolated opcode cost. The earlier
[XSAVE header-memory lesson](xsave-zero-mask-still-needs-header-memory.md)
concerns alignment and faults; [XRSTOR header selection](xrstor-selection-keeps-header-and-mxcsr-obligations.md)
concerns restore semantics. This finding concerns destination initialization.
Architecture and safety rules remain in [design.md](../design.md) and
[AGENTS.md](../../AGENTS.md).

Treating the instruction as complete destination initialization is simple but
contradicts the observed retained payload and reserved bytes. Preserving the
opcode, header interpretation and conditional payload effects fits Linux's
memory behavior and [design P1/P4](../design.md#required-properties), with more
compiler effect-model effort. Initializing memory as a separate source operation
can create a valid restore input where the source requires it; inserting that
operation as a replacement for XSAVEC would add observable stores. The control
adopts neither rewrite, and establishes no stock verifier contract for the FPU
operation. Its full-window timing cannot price either design option.
[Measured setup, bytes and limits](../../experiments/proto/archive/native-abi/xsavec-initial-bytes/analysis.md).

## Decision and rule location

The native control records conditional memory effects, without adding a product
rule. [Design Compilation and KOperations](../design.md#architecture) owns
instruction fidelity; [AGENTS.md](../../AGENTS.md) owns execution-evidence scope.
An eventual lowering must preserve which bytes the source initializes before
ordinary reads or publication; successful saving alone supplies no such fact.
This requirement follows the retained-byte observations above, rather than a
completed verifier implementation.

## Notice it early

Use two destination fillers, initial and noninitial states, MXCSR-only changes,
selected/unselected components and reserved-header checks. Keep valid restore
images separate from diagnostic canaries; compare the before/after bytes and
the header's state meaning separately. Changed bytes cannot expose stores that
reproduce the filler. These controls appear in the
[executed probe and independent audit](../../experiments/proto/archive/native-abi/xsavec-initial-bytes/analysis.md);
faulting mappings and other layouts need their own evidence.

## Related lessons

[Zero-mask header memory](xsave-zero-mask-still-needs-header-memory.md),
[XRSTOR selection](xrstor-selection-keeps-header-and-mxcsr-obligations.md),
[restore-dependent optimized saves](xsaveopt-destination-depends-on-restore-history.md).
