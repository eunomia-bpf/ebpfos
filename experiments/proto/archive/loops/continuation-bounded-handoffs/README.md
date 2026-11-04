# Repeat record handoffs in a bounded compiled loop

**Question.** Can a bounded compiled outer loop repeat several record handoffs
before returning, preserving remaining Linux progress and source read order
without changing verifier limits?

**Setup.** C++ LLVM emits outer entry ceilings 1/2/4/8, each calling the same
private, non-inlined single-handoff function. A pending call copies the 80-byte
record, invalidates its old phase and selects the destination. Exhausting the
entry ceiling returns pending; the controller resumes that selected record.
The step, reader and copy remain global and independently verified. Fresh
separate native Linux and stock-verifier/JIT KVM guests run 1,961 inputs per
form. Per-call diagnostics check executing record addresses and selectors even
within one entry. No record writes occur between resumes. Only the named
`strpbrk` leaf is extracted; no product or kernel change.

**Result.** All four admit with unchanged limits and 284 loaded BPF slots.

| Handoffs allowed per entry | Processed instructions | JIT bytes | Outer entries |
|---|---:|---:|---:|
| 1 | 486 | 1,439 | 464,308 |
| 2 | 768 | 1,440 | 234,677 |
| 4 | 1,301 | 1,440 | 119,893 |
| 8 | 3,015 | 1,440 | 62,773 |

Every form completes the same 458,425 handoffs. All **7,844 comparisons** retain
Linux pointer results, both arrays and **1,854,280 ordered byte reads**, zero
errors. The longest case completes **261,631 handoffs**, well beyond the entry
ceiling. All 1,849,388 address comparisons and 1,857,232 selector checks pass.
The last copy at each pending return is checked byte-for-byte; intermediate
copies are covered by address/read/result controls, not separate byte snapshots.

**What it teaches.** An entry ceiling can reduce invocations while carrying
source progress to later entries. More handoffs increase verifier work without
increasing this form's loaded code size. No latency/cycle benefit is measured.
A private helper also needs matching LLVM/debug/BTF linkage: inherited global
metadata rejected all first-attempt calls after seven instructions. Repairing
its actual local name/linkage leaves every executable section identical.
The intervening C++ build failure and all three attempts are retained.
Native orchestration and source-pointer/context lifetime obligations remain.

[Analysis](analysis.md), [compiler measurements](measurements.csv),
[execution](execution.csv), [one](bound-1-cases.csv), [two](bound-2-cases.csv),
[four](bound-4-cases.csv), [eight](bound-8-cases.csv), [Linux controls](native.csv),
[BTF fields](btf-fields.csv), [function linkage](functions.csv),
[code comparison](code-comparison.csv), [allocations](allocations.csv),
[attempts](attempts.csv) and the
[existing linkage lesson](../../../../../archive/lessons/compiler-subprogram-symbols.md).
Compressed raw: `results/proto-continuation-bounded-handoffs-20261012-01/`,
`-02/` and `-03/` under the same prefix.

```sh
python3 experiments/proto/archive/loops/continuation-bounded-handoffs/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/continuation-bounded-handoffs/extract.py \
  --raw results/proto-continuation-bounded-handoffs-20261012-03 \
  --failed-raw results/proto-continuation-bounded-handoffs-20261012-01 \
  --build-failure results/proto-continuation-bounded-handoffs-20261012-02
```

Next compiler question: can removing the handoff helper's unused context
argument let it verify independently as a global function, while retaining
bounded-loop admission and the same source behavior?
