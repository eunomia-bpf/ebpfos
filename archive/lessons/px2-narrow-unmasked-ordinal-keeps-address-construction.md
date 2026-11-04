# Narrowing an unmasked ordinal retained command-address construction

A smaller unsigned source index can retain repeated integer address formation where a wider index becomes pointer progress. Here narrower source/native text coincided with larger BPF/JIT text and more processed verification work, despite fewer total/peak states.

## What happened

On 2026-10-10, [2cd9e3d6](https://github.com/eunomia-bpf/ebpfos/commit/2cd9e3d625642b25c8d77103cf59e2aadd87994c) published the following bounded stock KVM comparison and adjacent CSVs.

The [unmasked-width prototype](../../experiments/proto/archive/loops/bpf-loop-paired-unmasked-width/README.md)
changes only an unmasked command ordinal and its inlined helper parameter
from unsigned long 64-bit to unsigned 32-bit. Both make an odd first visit
and count down two-visit groups at bounds 31/32/33. Valid command indices
0–32 neither overflow nor wrap. Clang 18.1.3/LLVM 18 BPF v3 code runs in one
real KVM guest reporting Linux 7.1.8 #10, with unchanged stock verifier,
JIT and budgets. Native variants execute separately, untimed.

[Saved code](../../experiments/proto/archive/loops/bpf-loop-paired-unmasked-width/loop-code.csv)
retains i32 ordinal PHIs and zero extensions before command addresses in
narrow optimized IR. Wide code generation emits an advancing map pointer
with group loads at offsets -1/0; narrow BPF retains scalar `w9`, constructs
the two group command addresses with map bases, and advances the scalar
with 32-bit arithmetic. Mask removal alone did not obtain pointer progress.
Unsigned wrap semantics differ outside this bounded source domain, but the
measurements do not identify a particular LLVM pass decision.

[All six stock loads admit](../../experiments/proto/archive/loops/bpf-loop-paired-unmasked-width/admission.csv).
Narrowing adds 32,406 processed instructions at bound 31 and 55,775 at 32/33.
Total states fall by 167/19 and peak states by 81/34 respectively. Maximum
states per instruction rise by two at 31 and fall by one at 32/33. Successful
logs contain final statistics only; lower state counts did not mean lower
processed work, and the comparison does not isolate one pruning mechanism.

Narrow entries grow from 155 to 159 BPF slots and from 732 to 750 entry JIT
bytes, while native entries shrink from 657 to 625 bytes. Both retain 16-byte
frames, two static stack loads/stores and 24 direct call sites, with eight
shared recurrence bodies having zero-byte BPF frames. No cycles were measured.
All 3,168 BPF and 3,168 native valid-domain checks match a 4,096-case independent
oracle, without proving intermediate writes or Linux equivalence. Smaller
source integer width and smaller native text did not predict BPF text or
verification cost. This supplies no generic lowering, speedup or WK gain.

Raw: `results/proto-bpf-loop-paired-unmasked-width-20261010/`. The cited README
and adjacent CSVs analyze the KVM run; compressed sources, compiler output,
stock logs, public dumps and generated work remain. No full-image batch,
canonical input copy, kernel/product change or bytecode rewriting.

## Root cause

The narrow optimized IR keeps zero extensions and the emitted BPF rebuilds command addresses from scalar progress; wide output carries a biased pointer. General unsigned wrap semantics differ, while the measured domain never wraps. Attributing this difference to a particular LLVM pass or verifier pruning decision would be inference: the report provides output inspection and final statistics only. [Code and scope](../../experiments/proto/archive/loops/bpf-loop-paired-unmasked-width/README.md).

## Options and trade-offs

The narrow form saves 32 native text bytes but adds four BPF slots, eighteen JIT bytes and 32,406/55,775 processed instructions; neither form saves the sixteen-byte frame or two spills. The wide form uses pointer progress and less processed work, while narrow total/peak states are smaller. Preserving source width is necessary outside a proved equivalent domain; changing it generically would require actual Linux range/wrap/effect reasoning at compiler effort. Both stock-admitted forms retain tested visit and volatile-read order under [Design P2/P4/P6](../../docs/design.md). No CPU speed, generic lowering or whole-image gain was measured.

## Decision and rule location

This remains a control under its [prototype README](../../experiments/proto/archive/loops/bpf-loop-paired-unmasked-width/README.md). [Design](../../docs/design.md) owns faithful source arithmetic and stock admission; [AGENTS.md](../../AGENTS.md) owns real execution scope. Removing masks does not by itself establish pointer progress or permission to change width.

## Notice it early

Inspect actual command-address formation after code generation, including zero extensions and pointer bias. Compare all state/work counters alongside spills and text sizes. Prove the access/wrap domain and retain empty/one-visit controls before generalizing the bounded result.

## Related lessons

[Wide unmasked ordinals](px2-unmasked-ordinal-becomes-biased-pointer.md), [explicit pointer progress](px2-paired-command-pointer-keeps-spills.md), [ordinal width](px2-wide-paired-ordinal-keeps-frame-and-states.md), [proof work versus states](px2-loop-exit-proof-work-versus-states.md).
