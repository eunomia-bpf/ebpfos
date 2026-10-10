# A 32-bit check bounded a different index copy

The first [hard-interrupt fault fixture](../../experiments/proto/hard-interrupt-faults/README.md)
rejected before test execution. Clang 18.1.3/BPF v3 emitted a 64-bit context
index load into R7, a 32-bit copy into W2, then a `W2 > 3` rejection branch.
It spilled that bounded copy and later truncated the original R7 through
two shifts. The verifier retained the spilled copy's range 0–3, while R7
still had range 0–`UINT32_MAX` at the helper boundary. The indexed result
address used R7 times the 56-byte cell size and rejected as `R1 unbounded
memory access` at its first access. Raw verifier and object evidence:
`results/px3-hard-interrupt-faults-20261010-01/`.

The source check was present, but the emitted register flow did not carry
its range to the register used in address arithmetic. Inspect the checked
value and the actual indexed value separately, including truncations and
spills; source-level bounds alone do not establish a stock verifier result.
This observation does not identify a helper invalidating an already bounded
register or justify a change to verifier analysis.

For this diagnostic, the native producer's case numbers are exactly 0–3.
The final fixture describes that closed set with an explicit two-bit mask.
It admitted unchanged stock verification and completed all 3,072 compiled
calls in run 02. That selector is lossless for the fixture's measured inputs;
it changes behavior outside that set and is not a generic lowering for the
original checked-index program or a WK fix. P3/P4 in [design.md](../design.md)
still requires faithful source bounds and values for product compilation.

Both runs' admission verdicts and the final execution/context data are
committed as CSV next to the prototype README. The initial rejection
provides no interrupt fault-recovery measurement.
