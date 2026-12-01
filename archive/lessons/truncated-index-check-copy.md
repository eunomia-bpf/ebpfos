# A 32-bit check bounded a different index copy

A source check can constrain a copy of an index while the emitted address calculation uses another register. The source bound is insufficient for stock admission if truncations and spills do not carry the useful range to the actual memory access.

## What happened

On 2026-10-10 [a87ae26c](https://github.com/eunomia-bpf/ebpfos/commit/a87ae26c) retained the initial rejection and completed fixture control below. Their [CSV](../../experiments/proto/archive/native-abi/hard-interrupt-faults/measurements.csv) distinguishes both load outcomes; this workstream did not rerun either.

The first [hard-interrupt fault fixture](../../experiments/proto/archive/native-abi/hard-interrupt-faults/analysis.md)
rejected before test execution. Clang 18.1.3/BPF v3 emitted a 64-bit context
index load into R7, a 32-bit copy into W2, then a `W2 > 3` rejection branch.
It spilled that bounded copy and later truncated the original R7 through
two shifts. The verifier retained the spilled copy's range 0–3, while R7
still had range 0–`UINT32_MAX` at the helper boundary. The indexed result
address used R7 times the 56-byte cell size and rejected as `R1 unbounded
memory access` at its first access. Raw verifier and object evidence:
`results/px3-hard-interrupt-faults-20261010-01/`.

The same register-flow trap recurred in real Linux `inat_get_avx_attribute`. WK `035509` rejected offset 8,160 into its 1,024-byte table while another byte-masked copy carried the source comparison. On 2026-10-10 [3aa53b3a](https://github.com/eunomia-bpf/ebpfos/commit/3aa53b3addc46efd804efef3668fc21c1b3279de), branch splitting, wider comparisons and an argument-buffer word load followed by truncation all retained rejection. Direct source-width loading through that existing buffer admitted the original function independently: 65 emitted / 66 processed instructions versus the rejected 66-instruction baseline. Both direct and freshly prepared source-width trials pass; failed trials stay in the [report and CSV](../../experiments/v-verifier/SCALAR-REGRESSION-20261010.md), raw `results/v-guard-regression-20261010.tar.gz`.

A separate generic source-width control validates three named global bodies and matches 4,096 native/BPF KVM pairs across six output words and valid/error OR/AND branches. It does not execute the original Linux closure. LLVM 18.1.3/BPF v3 uses unchanged verifier rules/limits; focused original admission uses the canonical image, while differential execution uses canonical native Linux separately from the recorded BPF test image #108. Host-only controls cover 4,044 value/effect comparisons at 8/16/32-bit widths, extracted callers, endian field selection and idempotence. Full-image recovery remains WK's measurement. [Actual identities and trial extract](../../experiments/v-verifier/SCALAR-REGRESSION-20261010.csv).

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
original checked-index program or a WK fix. P3/P4 in [design.md](../../docs/design.md)
still requires faithful source bounds and values for product compilation.

Keeping the original checked-index program preserves its complete API but retains the observed rejection. A generic compiler repair would need to preserve the original out-of-range behavior while carrying its range through the real address value, at analysis and control effort. A mask is a cheap lossless selector only for this producer's closed fixture domain; applying it to arbitrary Linux inputs would change behavior. Changing stock register analysis or budgets is outside the design. No code-size, runtime-speed or whole-image gain follows from this diagnostic correction.

The fixture's two-bit mask is cheap and lossless only for its four-case producer. The later product repair instead keeps the original source comparisons and all error paths, selecting the existing scalar buffer and loading its 8/16/32-bit field once so comparison and index use the same value. It adds caller packing/ABI and compiler work; the annotation promises only a slot choice, never a bound or pointer authority. Big-endian field selection and extracted caller/declaration consistency require controls. Keeping separate masked copies avoids that ABI change but retains the measured rejection; a general input mask would change Linux behavior. Runtime cost and whole-image recovery are unmeasured. [C++ repair and controls](https://github.com/eunomia-bpf/ebpfos/commit/3aa53b3addc46efd804efef3668fc21c1b3279de), [idiom](../history/idioms/scalar-entry-extension.md).

## Decision and rule location

The [fixture](../../experiments/proto/archive/native-abi/hard-interrupt-faults/analysis.md) owns its four-case selector. The later [scalar-entry idiom](../history/idioms/scalar-entry-extension.md) owns the generic source-width buffer repair; [scalar_index_arguments.h](../../tools/componentizer/idioms/scalar_index_arguments.h) selects eligible source argument uses and the existing packet pass emits the narrow load. [Design P2/P3/P4](../../docs/design.md) owns faithful generic lowering; WK alone measures full-image recovery. This scope does not authorize changing unrelated verifier analyses.

## Notice it early

Track the checked register, any saved copy and the exact indexed address after helpers, truncations and spills. Retain the terminal memory-access register state before changing the fixture. Compare the old source's full input behavior with the new selector's domain before calling it a compiler fix.

## Related lessons

[Byte countdown relations](px2-paired-byte-counter.md), [scalar entry extension](scalar-entry-extension.md), [hard-interrupt recovery](hard-interrupt-load-fixup.md), [synthetic entry contracts](synthetic-entry-memory.md).

Both runs' admission verdicts and the final execution/context data are
committed as CSV next to the prototype README. The initial rejection
provides no interrupt fault-recovery measurement.
