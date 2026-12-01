# One emitted static callee still incurred proof work at each call site

Sharing one emitted loop body does not necessarily share its verification.
Caller-context checking can repeat expensive loop analysis even when static
and independently verified global programs have equal code sizes.

## What happened

The [repeated-loop prototype](../../experiments/proto/archive/loops/repeated-loop-calls/analysis.md)
compiled static/global pairs with 1, 2, 8, 32 and 128 call sites to the same
nine-slot unsigned recurrence loop. Its count mask is part of the toy source
operation. All ten callee bodies were byte-identical, with one emitted copy
per object; caller instruction bytes matched within each linkage pair
before ELF relocations. Linkage and call metadata differed.

On 2026-10-10,
[9af44287](https://github.com/eunomia-bpf/ebpfos/commit/9af44287)
recorded LLVM 18.1.3/O2/BPF v3, stock Linux 7.1.8 #10 (`2d3e88d9f`),
one-vCPU KVM, ordinary program BTF and unchanged verifier limits.
Canonical stock KVM admitted all ten objects. Static proof
work was 338 / 676 / 2,684 / 10,708 / 42,804 processed instructions, versus
330 / 337 / 373 / 517 / 1,093 for independently verified globals. Every
global retained named `recurrence` success. At 128 sites, static total/peak
states were 854/854 versus 70/70 for global linkage. Emitted/translated
counts and JIT lengths matched within each pair. All 20,480 executed results
matched the native oracle; this is a verifier-work experiment, not a cycle
benchmark.

Raw `results/proto-repeated-loop-calls-20261010/` (~2.9 MiB compressed)
retains executed sources, optimized IR, symbols, caller byte comparisons,
KVM serial, verifier logs and every native comparison. All level-one logs
were complete and under 200 bytes; the 8-MiB capacity did not limit this control.

## Root cause

Sharing a machine-code body does not guarantee that the verifier can share
its proof across static call sites. In the measured counts from 2 through
128, static work grew by 334 processed instructions per added site, whereas
global work grew by six. The independently bounded global avoided repeated
loop analysis while callers still contained and executed every call. This
is an observed slope for one source shape, not a bound on arbitrary kernel
functions or a prediction of the first limit a larger example would hit.

## Options and trade-offs

The [caller-bound lesson](px2-global-loop-caller-bounds.md) supplies the other
half of this trade-off: a global loses ordinary scalar bounds established
only by its caller. Its independent body must have sufficient information
for verification. Static linkage preserves caller information but repeated
analysis costs load-time proof work; a global's independent proof reduced
that work here without reducing executed calls or JIT sizes. This fixture
supplies its bound through source semantics; inserting its mask into Linux
would change behavior. Recovering sound independent contracts takes compiler
effort and must use stock-supported facts under [Design P3/P4/P9](../../docs/design.md).
Neither byte sharing nor this proof-work reduction establishes a runtime
performance gain. Raising budgets would leave the repeated analysis in place
and violates the existing repository rule.

## Decision and rule location

The existing source-equality and honest-evidence requirements are in
[CONTRIBUTING.md](../../CONTRIBUTING.md); the compilation architecture is in
[design.md](../../docs/design.md). Neither experiment supplies a product lowering
or WK admission credit. Linkage is a proof-boundary choice whose caller facts
and independent callee obligations both matter; no verifier rule changed.

## Notice it early

Count actual call sites and inspect emitted body multiplicity separately
from processed instructions/states. Keep source, caller bytes and callee
bytes equal where possible, and record linkage/relocation differences.
Measure several finite counts before claiming work is shared; report work
counts separately from wall time, JIT bytes and execution cycles.

## Related lessons

[Caller bounds across globals](px2-global-loop-caller-bounds.md),
[global verification attribution](global-verification-attribution.md),
[proof-driver work before the root](verifier-driver-budget-before-root.md),
[small-loop proof cost](px2-loop-proof-work.md).

## Real Linux bitmap arithmetic boundary (2026-10-11)

The [bitmap popcount prototype](../../experiments/proto/archive/loops/bitmap-popcount-boundary/analysis.md)
outlined the two `llvm.ctpop.i64` sites in the saved `__bitmap_weight` body
into one noinline scalar helper. Stock Linux 7.1.8 #10, LLVM 18.1.3/BPF v3
and real four-vCPU KVM admitted all three static-root controls with a diagnostic
0–4,096-bit caller range. Inline/global-helper/static-helper work was
1,936/907/2,203 processed instructions, with 23/20/32 total and peak states.
Both outlined helpers had the same 24-slot body, and the bounded global had
a named independent success. Root plus helper shrank from 92 to 72 slots;
root stack fell from 24 to 16 bytes. Smaller code alone did not mean less
verification work. The range is diagnostic, not an actual-caller proof.

All three unrestricted global roots still reached 1,000,001 instructions;
none completed the root or reached a named independent helper check. A
scalar arithmetic boundary can reduce work once a loop extent is known,
but does not bound that extent. Separate native KVM execution of the original
and outlined saved bodies matched an independent bit oracle on 8,192 inputs;
no BPF entry executed, no cycle cost or WK admission gain was measured.
Raw: `results/proto-bitmap-popcount-boundary-20261011/`; the adjacent admission,
shape, named-check and native CSVs preserve counts. Initial unnamed-parameter
loads discarded BTF and failed at a scalar read before the loop; the
[parameter lesson](unnamed-btf-function-parameters.md) records that correction.

## Real scalar rotate boundary after a loop cut, 2026-10-13

The [ChaCha prototype](../experiments/proto/archive/native-abi/chacha-round-verification/analysis.md)
compares one complete source loop with 32 constant i32 rotate sites, four
outlined scalar helpers, and the unchanged source back-edge cut. Both uncut
forms reach 1,000,001 processed instructions despite only 588/593 emitted
function slots. Outlining arithmetic alone does not settle the loop extent.

After cutting the loop, the independently checked sixteen-step group processes
1,370 instructions; outlining the rotates reduces this to 1,073. It increases
emitted slots 906→951, JIT bytes 3,998→4,484 and LLVM local stack 112→152
bytes. All 1,824 compiled comparisons preserve 46,080 source accesses and
23,040 deferred final stores against separate native KVM, zero errors. The
unchanged record has 83 spills/712 bytes; no carried-state encoding is refined.
The initial inherited-hidden step has caller-context proof and is retained
separately from the corrected global checks, as recorded in
[global attribution](global-verification-attribution.md). Raw is compressed
under `results/proto-chacha-rounds-20261013{,-global}/`.

This is a proof-work/code-size trade-off, not a runtime speed measurement or
WK gain. Global scalar contracts make the arithmetic reusable for verification;
they do not make an unrestricted source loop small enough by themselves.
