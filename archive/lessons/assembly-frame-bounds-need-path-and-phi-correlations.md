# An assembly frame bound needed caller and phase correlations

A valid caller count interval can still leave a lifted assembly frame access
apparently out of bounds when count and phase PHIs lose their relationship.
Applying facts from a later iteration to an earlier PHI input would also turn
that attempted repair into an unsound frame proof.

## What happened

On 2026-10-10 the [earlier frame diagnostic](loop-scalar-range.md) found
argument 3 `[64,65537)` at the guarded `sha256_finup_2x` call, yet retained
offset `[65,2147483769)` at an eight-byte store into a 128-byte frame at
`pc.2042`. The direct range and an initial PHI-transfer trial did not lift it.
The later [f6fcd666d correction](https://github.com/eunomia-bpf/ebpfos/commit/f6fcd666dbeec274ec9b8f0c73da9e946198a5a8)
preserves exact SUB/CMP equality, inverse predicates and sibling-PHI incoming
constraints. Direct C callers get variants only for ranges proved at their
own call and separately established native upper-register facts.
[Producer analysis](../../experiments/p-asm-files/BATCH.md),
[counted outcomes](../../experiments/p-asm-files/correlated-frames-20261010.csv).

All-120 lifting remains 29 ordinary definitions, 47 aliases and 44
unavailable, with one additional caller-qualified SHA-NI definition and no
lost definitions. Unknown/exported/escaped entries remain unconstrained.
Thirty private-frame and seventeen batch host methods pass, including
overrun, changed-phase and stale-iteration refusals. Scoped WK stages still
reject the new definition at the 512-byte BPF stack limit and the actual C
caller for unsupported stack arguments. There are zero new image admissions.

Eight literal-length contexts match all 1,024 separate native/BPF KVM pairs;
canonical `2d3e88d9f` admits that representative but lacks syscall test-run,
so execution uses existing L1 `070ca0e24`, limits unchanged. The variable
length representative still rejects stack pointer subtraction; merged-call
failures and failed diagnostic overlays remain retained. LLVM 18.1.3;
raw `results/p-sparse-frame-20261010.tar.gz` includes source, all-120/scoped
results, host controls and both guest records. This is not admission or
execution of the original SHA closure. [Same report/CSV](../../experiments/p-asm-files/BATCH.md).

## Root cause

Count and phase use common loop PHIs for block processing and finalization.
A scalar interval alone loses the incoming-path equality needed at the frame
access. The correction constrains selected incoming values using sibling
outputs and keeps only immutable argument constraints across a PHI, because
backedges change dynamic instruction versions. This is source-backed analysis;
the negative controls test specific stale-iteration/phase mistakes, not a
general proof of every possible path. [Frame analysis](../../tools/componentizer/plan/asm_private_frames.h),
[batch controls](../../tools/componentizer/plan/test_asm_file_batch.py).

## Options and trade-offs

These alternatives are inferred from the retained trials and implementation.
Using only independent intervals is simple and conservative but misses this
safe caller context. Inventing a smaller count cap or adding a fallback would
alter valid Linux behavior. Propagating all later instruction facts through
loop PHIs risks proving the wrong iteration safe. Source-derived local range
variants and edge/sibling correlations retain actual modular arithmetic and
caller conditions, with analysis, grouping and variant-code effort. Escaped
and unconstrained calls cannot borrow those assumptions. Native register
extension remains a separate machine-ABI obligation.

Jump threading was tried but, after its harness crash was repaired, still
proved no frame gain and was withheld. The published correlation rule removes
one lifting barrier; stock stack/call restrictions still decide compilation
and admission. No measured runtime clock ranks these options. The choices fit
[Design P1/P2/P3/P4/P9](../../docs/design.md): generic MC/IR analysis, real source
semantics, per-function units and unchanged verifier limits, with whole-image
gain and full-domain differential evidence still required.

## Decision and rule location

[Private-frame validation](../../tools/componentizer/plan/asm_private_frames.h)
owns bounds/initialization checks; the [function lifter](../../tools/componentizer/plan/asm_function_lifter.h)
retains comparison predicates and the [batch lifter](../../tools/componentizer/plan/asm_file_batch.h)
binds proved direct callers to corresponding range variants. The
[design](../../docs/design.md) owns source fidelity and stock admission. This is no
new verifier rule, independent-entry contract or product-specific stack limit.

## Notice it early

Inspect the exact access range, its reaching phase PHIs and each incoming
edge before attributing a failure to the caller's interval. Test unknown
entries, escaped values, two equivalent callers, overrun, changed phase and
stale iterations. Then run the ordinary backend/stock check: reaching a valid
frame proof can expose a different real stack or call barrier.
[Control and scoped outcomes](../../experiments/p-asm-files/correlated-frames-20261010.csv).

## Related lessons

[Loop scalar bounds](loop-scalar-range.md),
[jump-threading analysis proxies](jump-threading-needs-analysis-proxies.md),
[callsite storage and active calls](percpu-callsite-storage-versus-call-activations.md),
[stock call depth](stock-call-depth-versus-generated-depth.md).
