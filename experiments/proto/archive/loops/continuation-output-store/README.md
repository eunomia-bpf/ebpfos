# Preserve a real callee's output store across suspension

**Question.** Does a callee's output-parameter store execute exactly once when
its real caller and callee are compiled into separately returning steps?

**Setup.** Extract only Linux `_parse_integer` and `_parse_integer_limit`.
The C++ LLVM cut keeps the eight-byte output object as a separate pointer
argument at each call. Its original 64-bit store remains in the compiled code;
a diagnostic observes the stored value, actual output value and preceding
read count. Compare one/sixteen-step entries with a negative compiler control
that restarts a completed child. Separate native and BPF KVM guests run 624
inputs per form, then three completed child and three parent resumes per case.

**Result.** All four forms verify independently with unchanged limits.
All **2,496 initial comparisons** match native results, output values,
**15,412 ordered reads**, **2,496 stores** and **2,496 source-call tuples**.
Correct forms preserve **1,248 complete store histories** through suspension
and 7,488 completed child/parent resumes: one source store, no replayed reads
or writes. The longest call yields 255 times. Output sentinels survive every
pending entry; input bytes and neighboring words remain unchanged.

The negative forms also verify, but completed-child re-entry causes **3,744
extra stores** and **23,118 extra reads**. Every final numeric result and output
value still matches Linux. No new source call or child initialization is made
for those resumes. There are zero unexpected errors; repeated effects are
retained negative controls.

| Compiler form | Steps per entry | Processed instructions | BPF slots | JIT bytes |
|---|---:|---:|---:|---:|
| Retain child completion | 1 | 509 | 398 | 2,203 |
| Retain child completion | 16 | 667 | 556 | 2,883 |
| Restart completed child | 1 | 531 | 392 | 2,180 |
| Restart completed child | 16 | 689 | 550 | 2,860 |

**What it teaches.** Pass write authority separately from saved scalar bits,
and retain completed progress. A final output snapshot can hide repeated
stores of the same value. This establishes an eight-byte output contract in
this fixture; input/output aliasing, typed string lifetime, source faults,
concurrent resumes and compiled re-entry remain open.

[Analysis](analysis.md), [measurements](measurements.csv), [execution](execution.csv),
[native controls](native.csv), [store history](stores.csv), [layout](frame-layout.csv),
[interfaces](functions.csv), [BTF fields](btf-fields.csv), [code comparison](code-comparison.csv),
[attempts](attempts.csv), [correct one](variant-101-cases.csv),
[correct sixteen](variant-116-cases.csv), [negative one](variant-201-cases.csv),
[negative sixteen](variant-216-cases.csv), [correct re-entry](variant-101-resumes.csv),
[grouped re-entry](variant-116-resumes.csv), [negative re-entry](variant-201-resumes.csv),
[grouped negative re-entry](variant-216-resumes.csv).
Compressed raw: `results/proto-continuation-output-store-20261012-01/`
(execution passes; report rejects duplicate BTF group names) and
`results/proto-continuation-output-store-20261012-02/`
(names repaired; matching execution; report argument-shadow error retained).

```sh
python3 experiments/proto/archive/loops/continuation-output-store/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/continuation-output-store/extract.py \
  --raw results/proto-continuation-output-store-20261012-02 \
  --failed results/proto-continuation-output-store-20261012-01
```

Next compiler question: preserve source input/output aliasing across suspended
caller/callee steps.
