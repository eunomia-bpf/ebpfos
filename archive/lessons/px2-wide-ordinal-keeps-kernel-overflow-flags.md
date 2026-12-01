# Wide ordinal pointer progress survived the kernel overflow flag

Pointer progress can come from a wide integer ordinal even when the saved
ordinal arithmetic has no signed-overflow promises and its variable pointer-arithmetic instructions
have no inbounds annotations. Width and actual generated addresses matter.

## What happened

On 2026-10-10 [9dfa7f6b](https://github.com/eunomia-bpf/ebpfos/commit/9dfa7f6b141fe8d4286e1b79eb463db6148fa3fe), the [kernel-ordinal-width prototype](../experiments/proto/archive/loops/bpf-loop-paired-kernel-ordinal-width/README.md)
changes only a signed command ordinal and its inlined helper parameter from
int 32-bit to long 64-bit, keeping `-fno-strict-overflow` for all BPF and
separate native entries. Odd-first paired countdown loops use bounds 31/32/33;
indices never go negative or overflow. Shared recurrence bodies stay fixed.
Clang 18.1.3/LLVM 18 BPF v3 runs in one actual KVM guest reporting Linux 7.1.8
#10, with stock verifier, JIT and budgets unchanged.

[Saved code](../experiments/proto/archive/loops/bpf-loop-paired-kernel-ordinal-width/loop-code.csv)
keeps i32 versus i64 ordinal PHIs. Narrow BPF sign-extends both group indices
before forming command addresses. Wide BPF advances a biased map pointer by
two, with loads at offsets -1/0. Neither form has frontend signed-add nsw flags
or optimized inbounds GEP instructions; fixed-address constant expressions
remain inbounds, and wide optimized ordinal additions are plain add i64.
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
is emitted with plain ordinal additions and plain variable-address GEP
instructions there; it does not establish absence of all inbounds annotations. Successful stock
logs have statistics only, so one verifier pruning cause remains inference.

## Options and trade-offs

Keeping the kernel option and widening this bounded fixture saves BPF/JIT
text and processed work, keeps spills and grows native text. Higher peaks
coexist with less processed work. Generalizing a source-width change requires
actual Linux range, wrap and effect reasoning; this safe domain supplies no
permission to change arbitrary kernel arithmetic. Explicit pointer progress
under the same option is a next small comparison.

Retaining source widths and wrap behavior is low effort and preserves semantics; a compiler promotion needs actual range/effect reasoning before changing Linux's arithmetic. The measured wide fixture avoids two narrow sign extensions but is not proof that every source access is equivalent after widening. These alternatives fit [Design P2/P3/P4/P6](../../docs/design.md) only with unchanged stock budgets and source fidelity. Analysis/code-size costs and final native timing remain separate from processed verifier work; no performance speedup ran.

## Decision and rule location

The observation stays under its prototype README. [Design](../../docs/design.md) owns
faithful source arithmetic and stock admission; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns
real execution evidence. Final snapshots do not prove all intermediate writes,
faults or concurrency.

## Notice it early

Compare the actual compilation options, induction widths and emitted command
addresses alongside text, spills and every state/work counter. Distinguish
ordinal overflow annotations from unrelated range-proved arithmetic.

## Related lessons

[The flag's narrow-ordinal effect](px2-kernel-overflow-flag-reverses-ordinal-promotion.md), [wide ordinal pointer bias](px2-unmasked-ordinal-becomes-biased-pointer.md), [default-flags promotion](px2-derived-ordinal-restores-pointer-progress.md#px2-signed-ordinal-restores-pointer-progress).

The [later annotation correction](px2-inbounds-count-omitted-constant-expressions.md) records the five fixed runtime constant operands per preceding entry and separates instructions, runtime constants and debug constants. Original instruction counts remain valid.
