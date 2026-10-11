# Integer parser loop split into returning steps

**Question.** Can cutting the backedge of the real `_parse_integer_limit`
admit finite steps without shortening the source parse or changing verifier limits?

**Setup.** C++ clones the selected LLVM 18 source function, spills values that
cross blocks, and replaces its loop backedge with a pending return. Separate
native and stock-JIT KVM guests run the original and the steps on 544 inputs.
Step groups contain one, four or sixteen calls. No whole-image batch runs.

**Result.** The unsplit control rejects at 8,193 pending jumps. All three step
forms load; all 1,632 completed results match native Linux, including overflow
and 4,095-byte inputs. Four-/sixteen-step groups receive named independent
global-function successes. Their verifier work is 963/3,783 processed
instructions; the one-step entry needs 217. The record occupies 264 bytes.

**What it teaches.** A backedge cut removes this branch-work failure while
retaining the parser's accumulator, count, overflow flag and source progress.
The record and re-entry costs remain substantial. Source reads use a diagnostic
nofault helper: this establishes scalar control-flow behavior on mapped inputs,
not typed pointer admission, arbitrary fault equivalence or a compiled runtime.
Zero whole-image admission credit; no product or verifier change.

[Analysis](analysis.md), [measurements](measurements.csv), [comparisons](cases.csv),
[native oracle](native.csv), [WK priorities](priority.csv).
Raw: `results/proto-integer-parser-verified-steps-20261011-03/`, compressed;
attempts `-01` and `-02` are retained separately.

```sh
python3 experiments/proto/integer-parser-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/integer-parser-verified-steps/extract.py --raw results/<fresh-run>
```

The runner reads WK's prepared IR and existing image in place. Python only
orchestrates and reports; the LLVM transformation and libbpf controller are C++.
