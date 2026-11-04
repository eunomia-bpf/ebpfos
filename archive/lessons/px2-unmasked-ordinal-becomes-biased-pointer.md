# An unmasked wide ordinal became an advancing pointer with a different bias

An indexed source expression can become advancing-pointer BPF without compiling to the same pointer representation as explicit pointer source. Different bias and initialization preserved tested values here but changed text and verification work; source spelling alone cannot identify the verifier's input.

## What happened

On 2026-10-10, [72ce9f1d](https://github.com/eunomia-bpf/ebpfos/commit/72ce9f1d563ab1c0d723bc7737d149b92e41e3f6) published this stock KVM control and its adjacent CSVs.

The [unmasked-ordinal prototype](../../experiments/proto/archive/loops/bpf-loop-paired-unmasked-ordinal/README.md)
compares explicit volatile command-pointer progress with unsigned long
unmasked command indices around the same odd-first paired countdown loop.
Bounds 31/32/33 keep every command access within the 256-byte array.
Clang 18.1.3/LLVM 18 BPF v3 code runs in one real KVM guest reporting Linux
7.1.8 #10 with unchanged stock verifier, JIT and budgets. Native variants
execute separately in the same guest, untimed.

Optimized IR retains an i64 ordinal PHI and indexed addresses in the ordinal
source form. Code generation emits an advancing map pointer instead, carrying
it one byte ahead of the current command and loading offsets -1/0. Explicit
pointer source carries the current command address and loads offsets 0/1.
Both advance by two per group. Initialization differs too, as recorded in
[the loop extract](../../experiments/proto/archive/loops/bpf-loop-paired-unmasked-ordinal/loop-code.csv).
The ordinal form therefore acquires pointer progress without producing
identical bytecode: entries grow from 153 to 155 slots and 727 to 732 JIT
bytes. Both retain 16-byte frames and two static stack loads/stores. Native
entry sizes agree at 657 bytes, without establishing byte identity or speed.

[All six stock loads admit](../../experiments/proto/archive/loops/bpf-loop-paired-unmasked-ordinal/admission.csv).
Ordinal source adds eight processed instructions at bound 31, with identical
reported state totals and peaks. At 32/33 it adds 2,259 processed instructions,
reduces total states by 184 and maximum states per instruction by two, and
raises peak states by 17. Successful logs retain only final statistics;
source, pointer bias, initialization and layout changes do not isolate one
pruning cause. Different state counters cannot replace one another.

All 3,168 BPF and 3,168 native valid-domain checks match the independent
4,096-case oracle. This establishes no intermediate-write proof, Linux
equivalence or runtime gain. An unmasked index can obtain pointer progress
here, but the bounded source domain is essential to removing a circular
index mask. This is no general mask-removal rule or WK admission gain.

Raw: `results/proto-bpf-loop-paired-unmasked-ordinal-20261010/`. The cited README
and adjacent CSVs analyze the KVM run; compressed sources, compiler output,
stock logs, public dumps and generated work remain. No full-image batch,
canonical input copy, kernel/product change or bytecode rewriting.

## Root cause

The backend reformed indexed addresses into pointer progress while choosing a pointer one byte ahead of the current command. Its negative displacement and different initialization/layout remained visible to stock checking. The observed work/state changes cannot identify a pruning mechanism from final statistics alone; such a cause would be inference. [Actual code and differences](../../experiments/proto/archive/loops/bpf-loop-paired-unmasked-ordinal/README.md).

## Options and trade-offs

Explicit current-command pointers use offsets zero/one and smaller BPF/JIT text here; unmasked 64-bit ordinals yield offsets minus one/zero, two extra slots and five extra JIT bytes with the same frame and native text size. Both need the proved nonwrapping valid domain and retain volatile reads, visit order and recurrence effects. Keeping a circular mask covers different source semantics; removing it generically would require real Linux domain proof at additional compiler effort. Fewer total states at 32/33 coexist with more processed work and peak states, so no single counter selects the better general form. Both stock-admitted forms fit [Design P2/P4/P6](../../docs/design.md); runtime speed and whole-image gain remain unmeasured.

## Decision and rule location

No generic mask removal or source preference was adopted. The [prototype README](../../experiments/proto/archive/loops/bpf-loop-paired-unmasked-ordinal/README.md) owns this bounded comparison; [Design](../../docs/design.md) owns source fidelity and stock admission, and [AGENTS.md](../../AGENTS.md) owns honest execution claims.

## Notice it early

Inspect optimized IR and emitted address bias together; an ordinal PHI in IR does not establish repeated integer addressing in BPF. Compare displacements, initialization, layout, spills and every state counter. Confirm the entire access domain and retain empty/one-visit cases before generalizing mask removal.

## Related lessons

[Explicit command pointers](px2-paired-command-pointer-keeps-spills.md), [ordinal width](px2-wide-paired-ordinal-keeps-frame-and-states.md), [derived progress](px2-derived-ordinal-restores-pointer-progress.md), [source loop bound](px2-loop-equality-removes-constant-bound.md).
