# Moving a cold frame did not reduce this verifier's proof work

Moving an error path into a separate function can shrink the hot function's local frame without reducing total verifier state exploration or total generated code. Runtime rarity cannot justify skipping a reachable cold path during static verification.

## What happened

[4a2077ef](https://github.com/eunomia-bpf/ebpfos/commit/4a2077ef), the [cold-error outlining prototype](../../experiments/proto/archive/native-abi/cold-error-outlining/analysis.md),
loaded and executed two source variants in unchanged stock Linux KVM on
2026-10-10. Outlining a 128-byte local array and two bounded loops reduced
the global worker's BPF frame from 128 to zero bytes and its JIT text from
137 to 55 bytes. The frame remained in the error callee; total JIT text grew
from 252 to 284 bytes. The smaller worker avoided private-stack pointer setup
on its hot branch, but retained its machine frame pointer.

With 4,096 inputs per entry, verifier processed-instruction totals were
49,427 and 49,445; both explored 596 states, with peak 589. The cold loops
were already inside an independently verified global worker, so another
function boundary did not reduce state exploration. Runtime rarity and an
LLVM unlikely hint did not exclude the cold path from verification.

All 606 timed batch sums matched the native arithmetic oracle. Hot and rare
paired differences had middle-half spreads across zero; no hot-path gain was
established. All-error execution slowed, but the penalty varied markedly
between the initial short-batch guest and the longer-batch guest. See the
[performance attribution lesson](performance-attribution.md). Raw:
`results/proto-cold-error-outlining-long-20261010/` and
`results/proto-cold-error-outlining-20261010/`.

## Root cause

The loops already belonged to an independently verified global worker. Adding another global boundary moved their frame but left the same reachable state exploration. An LLVM unlikely hint describes expected execution frequency; it does not establish that a verifier path is unreachable.

## Options and trade-offs

Keeping the path inline avoids a second call and retains source behavior, but keeps the worker's 128-byte local frame. Outlining retains behavior in the tested control and removes that local storage; it adds a callee and grows total JIT text by 32 bytes. It is straightforward compiler work, with neither a measured hot-path gain nor reduced proof states here. Skipping the cold path would miscompile valid errors and violate stock verification. Choosing global or caller-context verification for real Linux functions needs a prototype and closure argument; this control cannot predict that gain. These trade-offs fit [Design P3/P4/P6](../../docs/design.md).

The 2026-10-10 real-core recurrence, published in
[3925dc19](https://github.com/eunomia-bpf/ebpfos/commit/3925dc19a570ebc6eadbbad40a35263db1fc890d),
also separates a proven compiler unroll bound from a valid caller contract.
Cutting only scalar arithmetic keeps effects and pointer facts in the caller,
with extra calls and total code; it does not supply structural progress.
Transporting the full boundary would need its six live XArray pointers and
reference/context facts as well as scalar bytes. Unrolling the proven small
inner loop spends code size to reduce explored work but leaves the outer
jump rejection. Inserting a request cap or changing the signed comparison is
easier and needs a source-equivalence argument absent here. Independent
arithmetic admission and smaller verifier work justify neither root admission
nor executed speed. These choices preserve [design P3/P4](../../docs/design.md#required-properties)
when original exits and effects remain; source-valid bounds and continuation
compilation are still obligations, not supplied by this prototype.
[Actual-core analysis/CSVs](../../experiments/proto/archive/loops/core-verifier-loop-cuts/analysis.md).

## Decision and rule location

Separate the claims: moving storage, reducing proof work, shrinking total
code and improving latency are different outcomes. This small control adds
no compiler rule or stock-admission gain for Linux. Compilation and P3/P6
remain in [design.md](../../docs/design.md); execution evidence in
[CONTRIBUTING.md](../../CONTRIBUTING.md).

## Notice it early

Compare each function's frame with the complete call tree's code and stack, inspect processed instructions and states, and exercise the cold path. Use paired measurements across hot, rare and all-error inputs; retain timing spreads and the changed batch recipe.

For a proposed cut, identify the actual first stock limit and inspect the
complete load as well as each generated global. A reduced instruction count
can coexist with unchanged states or an outer-loop jump stop. Record live
pointer facts across candidate boundaries and distinguish static edge counts
from executed transfers. The [nineteen actual loads and boundary tables](../../experiments/proto/archive/loops/core-verifier-loop-cuts/analysis.md)
retain those controls with no executed entries or WK gain.

## Related lessons

[Call-live spills](px2-call-live-value-spills.md), [zero-stack machine frames](px2-jit-zero-stack-frames.md), [performance attribution](performance-attribution.md), [per-function compilation](per-function-compilation.md).

## Recurrence: actual CORE basic-block cuts

The [core loop-cut prototype and CSVs](../../experiments/proto/archive/loops/core-verifier-loop-cuts/README.md)
extend this distinction to real source bodies in stock KVM. Three scalar
basic-block globals admit independently, but no kernel body gains admission.
`xas_find_marked` shrinks 328→273 instruction slots while its complete load
grows 348→353 and its loop still rejects after 132 processed instructions.
Its 64-byte frame remains. `__zone_watermark_ok` shrinks 156→135 slots with
unchanged states and the same 8,193-jump stop; its frame remains 24 bytes.
The cuts preserve every loop edge and effect. Smaller arithmetic functions
do not supply a ranking relation for a pointer walk or bound another CPU's
sequence-counter updates.

LLVM upper-bound unrolling actually removes the allocation inner loop and
reduces processed work 323,447→81,955 and states 3,854→907, but leaves the
same jump stop. The remaining IR-level maximum exceeds two billion because
an unsigned input becomes a signed loop index; it is not a valid Linux
request-size claim. Source-valid caller/object bounds and independently
verified global contracts remain distinct obligations. Full block splitting
also needs pointer facts: the largest XArray edge has fourteen live values,
six pointers and 87 packed bytes, with no measured dynamic transfer cost.

Raw: `results/proto-core-verifier-loop-cuts-20261010/`, analyzed by its README
and [analysis](../../experiments/proto/archive/loops/core-verifier-loop-cuts/analysis.md).
Nineteen load attempts, no executed entries and unchanged verifier limits.
Two initial missing-real-callee failures remain beside the repaired actual
callee links. Larger diagnostic buffers recover the named allocation
rejections lost from saturated small logs; missing historical prefixes are
not silently reclassified. No compiler rule, WK gain or general splitting
result follows. See [global caller bounds](px2-global-loop-caller-bounds.md)
and [log capacity](px2-verifier-log-capacity.md).
