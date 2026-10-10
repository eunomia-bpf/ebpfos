# Wide ordinal pointer progress survived the kernel overflow flag

Pointer progress can come from a wide integer ordinal even when the saved
ordinal arithmetic has no signed-overflow promises and its pointer arithmetic
has no inbounds annotations. Width and actual generated addresses matter.

## What happened

The [kernel-ordinal-width prototype](../../experiments/proto/bpf-loop-paired-kernel-ordinal-width/README.md)
changes only a signed command ordinal and its inlined helper parameter from
int 32-bit to long 64-bit, keeping `-fno-strict-overflow` for all BPF and
separate native entries. Odd-first paired countdown loops use bounds 31/32/33;
indices never go negative or overflow. Shared recurrence bodies stay fixed.
Clang 18.1.3/LLVM 18 BPF v3 runs in one actual KVM guest reporting Linux 7.1.8
#10, with stock verifier, JIT and budgets unchanged.

[Saved code](../../experiments/proto/bpf-loop-paired-kernel-ordinal-width/loop-code.csv)
keeps i32 versus i64 ordinal PHIs. Narrow BPF sign-extends both group indices
before forming command addresses. Wide BPF advances a biased map pointer by
two, with loads at offsets -1/0. Neither form has frontend signed-add nsw flags
or optimized inbounds GEPs; wide optimized ordinal additions are plain add i64.
Other range-proved arithmetic still carries overflow annotations.

All six loads admit. Widening saves 24,823 processed instructions at 31 and
113,695 at 32/33, nine BPF slots and 37 JIT bytes. Total states change by
+759/-211; peak states rise by 97/28. Both retain sixteen-byte frames and two
static stack loads/stores; native entries grow sixteen bytes. All 3,168 BPF
and 3,168 separate native checks match an independent oracle, untimed.
Wide unlinked entry text/all relocations exactly match the preceding run's
default-flags signed entries; narrow matches its flag-enabled signed entries.
Corresponding verifier counters reproduce. This is not loaded/JIT byte identity.

Raw: `results/proto-bpf-loop-paired-kernel-ordinal-width-20261010/`; historical
byte reference: `results/proto-bpf-loop-paired-overflow-flags-20261010/`.
The linked reports and adjacent CSVs retain key data; compressed raw remains.
No full Kbuild equivalence, CPU speedup or WK gain was measured.

## Root cause

The wide ordinal removes narrow sign extensions and final code generation
uses an advancing pointer. This is an observed output difference, not attribution
to one LLVM pass. Saved IR supports the narrower claim that this emitted code
does not require ordinal nsw or inbounds annotations there. Successful stock
logs have statistics only, so one verifier pruning cause remains inference.

## Options and trade-offs

Keeping the kernel option and widening this bounded fixture saves BPF/JIT
text and processed work, keeps spills and grows native text. Higher peaks
coexist with less processed work. Generalizing a source-width change requires
actual Linux range, wrap and effect reasoning; this safe domain supplies no
permission to change arbitrary kernel arithmetic. Explicit pointer progress
under the same option is a next small comparison.

## Decision and rule location

The observation stays under its prototype README. [Design](../design.md) owns
faithful source arithmetic and stock admission; [AGENTS.md](../../AGENTS.md) owns
real execution evidence. Final snapshots do not prove all intermediate writes,
faults or concurrency. Related: [the flag's narrow-ordinal effect](px2-kernel-overflow-flag-reverses-ordinal-promotion.md).

## Notice it early

Compare the actual compilation options, induction widths and emitted command
addresses alongside text, spills and every state/work counter. Distinguish
ordinal overflow annotations from unrelated range-proved arithmetic.
