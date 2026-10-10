# A 32-bit check bounded a different index copy

A source check can constrain a copy of an index while the emitted address calculation uses another register. The source bound is insufficient for stock admission if truncations and spills do not carry the useful range to the actual memory access.

## What happened

On 2026-10-10 [a87ae26c](https://github.com/eunomia-bpf/ebpfos/commit/a87ae26c) retained the initial rejection and completed fixture control below. Their [CSV](../../experiments/proto/hard-interrupt-faults/measurements.csv) distinguishes both load outcomes; this lane did not rerun either.

The first [hard-interrupt fault fixture](../../experiments/proto/hard-interrupt-faults/README.md)
rejected before test execution. Clang 18.1.3/BPF v3 emitted a 64-bit context
index load into R7, a 32-bit copy into W2, then a `W2 > 3` rejection branch.
It spilled that bounded copy and later truncated the original R7 through
two shifts. The verifier retained the spilled copy's range 0–3, while R7
still had range 0–`UINT32_MAX` at the helper boundary. The indexed result
address used R7 times the 56-byte cell size and rejected as `R1 unbounded
memory access` at its first access. Raw verifier and object evidence:
`results/px3-hard-interrupt-faults-20261010-01/`.

## Root cause

The source check was present, but the emitted register flow did not carry
its range to the register used in address arithmetic. Inspect the checked
value and the actual indexed value separately, including truncations and
spills; source-level bounds alone do not establish a stock verifier result.
This observation does not identify a helper invalidating an already bounded
register or justify a change to verifier analysis.

## Options and trade-offs

For this diagnostic, the native producer's case numbers are exactly 0–3.
The final fixture describes that closed set with an explicit two-bit mask.
It admitted unchanged stock verification and completed all 3,072 compiled
calls in run 02. That selector is lossless for the fixture's measured inputs;
it changes behavior outside that set and is not a generic lowering for the
original checked-index program or a WK fix. P3/P4 in [design.md](../design.md)
still requires faithful source bounds and values for product compilation.

Keeping the original checked-index program preserves its complete API but retains the observed rejection. A generic compiler repair would need to preserve the original out-of-range behavior while carrying its range through the real address value, at analysis and control effort. A mask is a cheap lossless selector only for this producer's closed fixture domain; applying it to arbitrary Linux inputs would change behavior. Changing stock register analysis or budgets is outside the design. No code-size, runtime-speed or whole-image gain follows from this diagnostic correction.

## Decision and rule location

The [fixture](../../experiments/proto/hard-interrupt-faults/README.md) owns its four-case selector. [Design P2/P3/P4](../design.md) owns faithful generic lowering; no product checked-index rule was implemented here.

## Notice it early

Track the checked register, any saved copy and the exact indexed address after helpers, truncations and spills. Retain the terminal memory-access register state before changing the fixture. Compare the old source's full input behavior with the new selector's domain before calling it a compiler fix.

## Related lessons

[Byte countdown relations](px2-paired-byte-counter.md), [scalar entry extension](scalar-entry-extension.md), [hard-interrupt recovery](hard-interrupt-load-fixup.md), [synthetic entry contracts](synthetic-entry-memory.md).

Both runs' admission verdicts and the final execution/context data are
committed as CSV next to the prototype README. The initial rejection
provides no interrupt fault-recovery measurement.
