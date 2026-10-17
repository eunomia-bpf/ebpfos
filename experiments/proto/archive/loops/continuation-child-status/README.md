# Keep child resume errors out of the caller's source result

**Question.** Does a failed child resume propagate its status without committing
an ordinary source result or completion phase in its suspended caller?

**Setup.** Reuse the real `parse_option_str`, `strlen` and `strncmp` closure
and its C++ LLVM loop cuts. Six inputs, two child call sites, two requested
pause depths and four compiler forms make 96 trials. Compare one and sixteen
caller steps per entry, with and without restoring generated error returns
after the generic cut translates source returns. Separate native and BPF KVM
guests run with the stock verifier and unchanged limits.

**Result.** All four forms verify independently. Correct forms return error
status `2` through **144 repeated failed resumes**, retaining the caller's
pending phase and result sentinel. Restoring only the saved child phase then
completes **48 native comparisons**, preserving **12,640 ordered reads**,
**136 call-argument tuples** and both arrays. Zero unexpected errors.

The negative forms also verify but produce **48 false completions**: caller
status `1`, completion phase `5`, source result `2`. Neither native Boolean
result is `2`. All 288 failed entries perform no source reads or source calls;
the affected child record remains byte-for-byte unchanged.

| Compiler form | Caller steps per entry | Processed instructions | BPF slots | JIT bytes |
|---|---:|---:|---:|---:|
| Restore error status | 1 | 633 | 463 | 2,595 |
| Restore error status | 16 | 704 | 526 | 2,880 |
| Treat error as source return | 1 | 638 | 467 | 2,601 |
| Treat error as source return | 16 | 709 | 530 | 2,886 |

**What it teaches.** A generic loop cut must distinguish source value returns
from compiler-generated resume statuses. Memory-safe code can still commit a
false result and lose the pending call. The error restoration removes the two
incorrect source-result/phase stores. This finite record-error test leaves
actual source faults, typed string lifetime and compiled re-entry open.

[Analysis](analysis.md), [measurements](measurements.csv), [execution](execution.csv),
[trials](trials.csv), [failed entries](failures.csv), [native controls](native.csv),
[record layout](frame-layout.csv), [code comparison](code-comparison.csv),
[interfaces](functions.csv), [BTF fields](btf-fields.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-continuation-child-status-20261012-01/`
(build failure; no guest) and `results/proto-continuation-child-status-20261012-02/`
(successful measurement).

```sh
python3 experiments/proto/archive/loops/continuation-child-status/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/continuation-child-status/extract.py \
  --raw results/proto-continuation-child-status-20261012-02 \
  --failed results/proto-continuation-child-status-20261012-01
```

Next compiler question: reconstruct a signed 32-bit callee result across caller
suspension, comparing the full value rather than only an equality test.
