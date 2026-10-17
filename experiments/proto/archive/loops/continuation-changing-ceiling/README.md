# Change the entry ceiling without changing saved source progress

**Question.** Can the ceiling change between pending resumes while preserving
the same completed Linux call and its exact read order?

**Setup.** One C++ LLVM-generated object, five loaded instances. The existing
entry checks a scalar ceiling of 1–128 and calls the independently verified
handoff helper. Native test code changes that scalar before each resume;
it does not rewrite either 80-byte record. Schedules are fixed 128, alternating
1/128 in both orders, repeating 1/8/32/127/128 and a deterministic varying
sequence. Separate native Linux and stock-verifier/JIT KVM guests compare
1,961 inputs per schedule. Full entry and byte-read traces are retained.

**Result.** Every instance admits at 2,592 processed instructions, 290 loaded
BPF slots and 1,473 JIT bytes, limits unchanged. Named independent checks for
handoff, step, reader and copy remain. Executable sections equal the previous
field-ceiling object; no compiler change was needed.

| Schedule | Source entries | Ceiling changes | Pending returns |
|---|---:|---:|---:|
| Fixed 128 | 5,403 | 0 | 3,442 |
| 1,128 alternating | 10,063 | 8,102 | 8,102 |
| 128,1 alternating | 8,810 | 6,849 | 6,849 |
| 1,8,32,127,128 repeating | 10,986 | 9,025 | 9,025 |
| Deterministic varying | 9,009 | 6,998 | 7,048 |

All **9,805 comparisons** preserve Linux pointers, both arrays and
**2,317,850 ordered reads**, zero errors. The entry trace checks all 44,271
source entries and 30,974 ceiling changes. Every pending entry consumes its
chosen ceiling, keeps a valid pending phase and retains the result sentinel.
Every schedule completes the same 458,425 handoffs, including the longest
261,631-handoff source call. Builds, guests and extraction pass first attempt.

**What it teaches.** In these measured calls, batching choices change return
points without changing source observations. The work allowance stays outside
the source continuation record. This does not prove all schedules, concurrent
quota changes or source-pointer lifetime, and measures no cycle benefit.

[Analysis](analysis.md), [measurements](measurements.csv), [execution](execution.csv),
[fixed control](schedule-0-cases.csv), [alternating one first](schedule-1-cases.csv),
[alternating 128 first](schedule-2-cases.csv), [repeating](schedule-3-cases.csv),
[varying](schedule-4-cases.csv), [entry checks](checkpoints.csv),
[Linux controls](native.csv), [interfaces](functions.csv), [BTF fields](btf-fields.csv),
[code comparison](code-comparison.csv), [layout](diagnostic-layout.csv),
[allocations](allocations.csv) and [attempt](attempts.csv).
Compressed raw: `results/proto-continuation-changing-ceiling-20261012-01/`.

```sh
python3 experiments/proto/archive/loops/continuation-changing-ceiling/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/continuation-changing-ceiling/extract.py \
  --raw results/proto-continuation-changing-ceiling-20261012-01
```

Next compiler question: preserve a caller's live values while a real callee
yields pending and later returns, keeping caller and callee as separate
verified steps rather than inlining their loops together.
