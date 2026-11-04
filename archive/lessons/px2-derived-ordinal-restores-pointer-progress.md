# A derived command ordinal became advancing pointer progress

Changing a source index from an incremented ordinal to a difference from
remaining work need not change the generated address progress. Attributing
verification or runtime cost to that source expression before inspecting
the final code can misidentify what the experiment actually compares.
[Measured source/code comparison](../../experiments/proto/archive/loops/bpf-loop-derived-command-index/README.md).

## What happened

On 2026-10-10, [6804fc67](https://github.com/eunomia-bpf/ebpfos/commit/6804fc6780fd6fa21345fac642afdc882e966187)
published the source-form comparison below.

The [derived-index prototype](../../experiments/proto/archive/loops/bpf-loop-derived-command-index/README.md)
compared two countdown source forms at guarded bounds 31, 32 and 33. A
control increments a separate unsigned command ordinal; its pair computes
`unsigned long step = records - left` each visit. Both consume the same
low-eight-bit command index, circular record visits and volatile recurrence
writes. One real KVM guest runs native variants separately and uses stock
verifier/JIT/budgets unchanged. Clang 18.1.3/LLVM 18 generate BPF v3 code;
the guest reports Linux 7.1.8 #10, built October 6, 2026.

The [saved code extract](../../experiments/proto/archive/loops/bpf-loop-derived-command-index/index-code.csv)
shows the derived subtraction and mask retained in optimized LLVM IR,
without a separate increasing ordinal PHI. LLVM uses the captured raw count
load for the subtraction, with the final eight-bit mask retaining the same
modular difference. The control has a promoted i64 increasing ordinal and
no command mask in optimized IR. Yet both BPF entries initialize an advancing
map pointer at the command array, read its byte each visit, increment the
pointer, decrement the remaining count, and test it against zero in 64 bits.
No explicit per-visit index subtraction survives BPF code generation.

Each paired ELF entry has 536 bytes, 67 slots/63 instructions, 11 conditional
branches and eight calls in the same order, with identical 12 relocation
records. Only eight bytes differ: two adjacent independent write pairs swap
order, at slots 10/11 and 21/22. This read-only comparison does not assert
loaded or JIT byte equality. Admitted programs use 659 translated slots and
3,872 JIT bytes, including a 328-byte entry; all 14 BPF frames are zero bytes.

[Stock admission statistics](../../experiments/proto/archive/loops/bpf-loop-derived-command-index/admission.csv)
match exactly within each pair: both bounds 31 and 32 admit with 359,921 and
658,361 processed instructions respectively; both bound-33 forms stop at
1,000,001 against the 1,000,000 limit, reporting `BPF program is too large`
and -7/E2BIG. Total/peak states and maximum states per instruction also
match. Stopped counters do not measure completion costs. The 2,080 admitted
BPF checks and 3,168 native checks match the independent oracle, including
empty sentinels. Only valid guarded counts are compared on execution;
rejected BPF forms are never executed. Successful logs lack detailed traces.

## Root cause

Different source arithmetic and optimized IR did not isolate subtraction
cost here: ordinary BPF code generation recovered pointer induction and
left measured admission and work unchanged. Inspect the emitted progress
before attributing a result to a source expression. This is no general
admission cutoff, pruning explanation, Linux lowering or WK gain; no cycles
or bounded-step re-entry costs were measured.

Raw: `results/proto-bpf-loop-derived-command-index-20261010/`, containing
compressed sources, compiler output, KVM serial/guest archive, full stock
logs, public code dumps and generated-work archive. The cited README
analyzes this run; adjacent CSVs retain its small key data. Compressed raw
remains and archived uncompressed work retires only after publication.
No whole-image batch, canonical input copy or product/kernel edit.

## Options and trade-offs

Retaining either source form preserves this guarded fixture's visits,
command reads and volatile recurrence writes; ordinary LLVM codegen gives
both the same advancing pointer and measured stock work. Choosing the
derived form for expected subtraction savings adds source complexity with
no demonstrated benefit. Forcing the arithmetic to survive would create a
different compiler experiment and require evidence that source effects and
stock admission remain intact. Adding caps or changing verifier budgets
would not answer the question. [Source and limits](../../experiments/proto/archive/loops/bpf-loop-derived-command-index/README.md),
[design P3/P4/P6](../../docs/design.md).

These are two fixed-domain fixtures, not a generic transformation of Linux
loops. A compiler rule would need the relation between captured count,
remaining count and every intervening effect. Bounds 31/32 retain identical
completed verification work; stopped bound-33 counters cannot estimate the
cost to finish. No CPU cycles or resumable-step costs were measured.
[Proof delta](../../experiments/proto/archive/loops/bpf-loop-derived-command-index/proof-delta.csv).

## Decision and rule location

No product rule was adopted. The [prototype](../../experiments/proto/archive/loops/bpf-loop-derived-command-index/README.md)
retains emitted-code, admission and execution evidence; [design Verification,
Performance and Measurement](../design.md) keeps these separate. The compiler
must preserve actual Linux work, and [implementation.md](../../docs/implementation.md)
requires a containing WK gain before crediting a generic lowering.

## Notice it early

Inspect optimized IR, unlinked instructions, relocations and final pointer
progress before naming a source-operation cost. Compare complete pairs and
stopped pairs separately, preserve valid-domain oracle checks, and do not
infer loaded/JIT byte identity from a small unlinked byte difference.
The [index-code extract](../../experiments/proto/archive/loops/bpf-loop-derived-command-index/index-code.csv)
caught the advancing pointer and independent-write swaps in this run.

## Related lessons

[Countdown work](px2-countdown-walk-verification-work.md), [equivalent wide guards](px2-wide-guard-source-forms-merge.md),
[loop counter direction](px2-loop-counter-direction.md), [two visits per iteration](px2-paired-branch-visits-trade-proof-work-for-text.md).

<a id="px2-signed-ordinal-restores-pointer-progress"></a>

<a id="px2-signed-ordinal-restores-pointer-progress-signed-ordinal-promotion-depends-on-arithmetic-compilation-rules"></a>

# Signed ordinal promotion depends on arithmetic compilation rules

A 32-bit source ordinal need not remain 32-bit after optimization. Signedness
changed pointer progress and verification work in a bounded fixture; its
compilation flags limit the result's applicability to Linux.

<a id="px2-signed-ordinal-restores-pointer-progress-what-happened"></a>

## What happened

On 2026-10-10 [9cdfbacb](https://github.com/eunomia-bpf/ebpfos/commit/9cdfbacb6d40078b136161f3286ec71f19fb9eb4), the [signedness prototype](../../experiments/proto/archive/loops/bpf-loop-paired-ordinal-signedness/README.md)
changes only an unmasked command ordinal and its inlined helper parameter from
unsigned 32-bit to signed int. Odd-first paired countdown loops use bounds
31/32/33, with nonnegative indices and no overflow. Clang 18.1.3/LLVM 18 BPF v3
uses default overflow rules. One actual KVM run on Linux 7.1.8 #10 keeps the
stock verifier, JIT and budgets unchanged; all six entries admit, and all
3,168 BPF and 3,168 separate untimed native checks match an independent oracle.

[Saved code](../../experiments/proto/archive/loops/bpf-loop-paired-ordinal-signedness/loop-code.csv)
shows signed frontend additions carrying `nsw`, promoted i64 ordinal PHIs,
and a generated advancing pointer with group command loads at offsets -1/0.
Unsigned output keeps i32 PHIs, zero extensions and repeated address formation.
Signed unlinked entry text and relocation records exactly match the preceding
unsigned 64-bit entries. This comparison does not claim loaded/JIT byte identity.
Signed entries save four BPF slots and eighteen JIT bytes but keep sixteen-byte
frames and two static stack loads/stores; native text grows thirty-two bytes.
[Processed work](../../experiments/proto/archive/loops/bpf-loop-paired-ordinal-signedness/proof-delta.csv)
falls by 32,406 at 31 and 55,775 at 32/33, while total/peak states rise.
Successful logs have final statistics only, without a pruning explanation.

Raw: `results/proto-bpf-loop-paired-ordinal-signedness-20261010/`; historical
byte reference: `results/proto-bpf-loop-paired-unmasked-width-20261010/`.
The linked reports and adjacent CSVs analyze both runs; compressed evidence
remains. No Linux function performance, whole-image gain or timing was measured.

<a id="px2-signed-ordinal-restores-pointer-progress-root-cause"></a>

## Root cause

The compiler output demonstrates promotion and pointer progress under default
signed overflow rules. It does not identify a particular LLVM pass or verifier
pruning cause. The pinned [kernel Makefile](../../kernel/Makefile), line 1140,
adds `-fno-strict-overflow`; this fixture omitted that flag. Its effect remains
unmeasured. Reading source signedness alone cannot establish the emitted
induction width or applicability to the kernel's arithmetic rules.

<a id="px2-signed-ordinal-restores-pointer-progress-options-and-trade-offs"></a>

## Options and trade-offs

The signed fixture saves BPF/JIT text and processed work, while growing native
text and reported states, without reducing spills. Changing unsigned source
arithmetic generically would need actual range, wrap and effect reasoning.
The next bounded comparison should apply the kernel overflow flag before
claiming any kernel compilation benefit.

Keeping the actual unsigned source and wrap behavior is faithful and requires no compiler change; promoting only a proved bounded nonwrapping induction needs range/effect analysis and compiler work. Assuming default signed no-overflow properties under different Linux flags can change observable arithmetic. The prototype measures no cost of such an analysis and no CPU speedup. Its unchanged stock admission and mixed code/work/state costs fit [Design P2/P3/P4/P6](../../docs/design.md) only as a bounded comparison, not a source rewrite.

<a id="px2-signed-ordinal-restores-pointer-progress-decision-and-rule-location"></a>

## Decision and rule location

This remains a prototype observation. [Design](../../docs/design.md) owns faithful
source semantics and stock admission; [AGENTS.md](../../AGENTS.md) owns real
execution evidence. The measured domain supplies no general Linux rewrite or
proof of every intermediate write, fault or concurrent behavior.

<a id="px2-signed-ordinal-restores-pointer-progress-notice-it-early"></a>

## Notice it early

Compare frontend overflow flags, optimized induction widths and final pointer
formation under the actual build options; inspect all work/state counters and
spills together. Include actual kernel overflow options before attributing a prototype transformation to Linux compilation. The effect of that flag remains unmeasured in this source snapshot.

<a id="px2-signed-ordinal-restores-pointer-progress-related-lessons"></a>

## Related lessons

The separate later [overflow-flag comparison](px2-kernel-overflow-flag-reverses-ordinal-promotion.md) now measures the previously open flag question, and the [wide-ordinal comparison](px2-wide-ordinal-keeps-kernel-overflow-flags.md) tests pointer progress with the flag retained. Those results do not retroactively change this default-flags experiment.

[Narrow unmasked ordinals](px2-narrow-unmasked-ordinal-keeps-address-construction.md), [wide ordinal pointer bias](px2-unmasked-ordinal-becomes-biased-pointer.md), [loop counter width](px2-loop-counter-width.md).
