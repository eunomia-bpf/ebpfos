# Returning steps for the option matcher

**Question.** Can the generic loop cut admit `parse_option_str` together with
its real `strlen` and `strncmp` bodies, retaining the saved option length,
comparison position and comma-scan position across four loops?

**Setup.** Extract this three-function closure from canonical Linux IR.
Inline both real helper bodies, then reuse the parser prototype's C++
backedge cut. A native KVM guest runs the original closure and a byte-read
observation clone; a separate stock-JIT guest runs the cut closure on the
same strings. The 1,471 cases include empty options, consecutive commas,
failed prefix boundaries, embedded NULs, all byte values and strings through
8,191 bytes. No whole-image run.

**Result.** Uncut rejects with `The sequence of 8193 jumps is too complex.`
Both returning forms admit. All 2,942 comparisons preserve the native result,
736,074 ordered byte reads and both input arrays, zero errors. Four loop
cuts and 39 conservative spills use one 360-byte record. The result sentinel
survives all 287,856 pending returns.

| Calls per entry | BPF slots | JIT bytes | Processed instructions | Pending returns |
|---:|---:|---:|---:|---:|
| 1 | 274 | 1,550 | 431 | 271,233 |
| 16 | 337 | 1,835 | 506 | 16,623 |

Step and byte reader verify independently; the sixteen-call group does too.
Verifier limits are unchanged, including the 1,000,000 processed-instruction
limit. The construction and both guests pass on the first run; a report
example index correction is retained in the raw output.

**What it teaches.** Cut the inlined control flow without replacing it with
a fresh token search. After an equal prefix with a failed boundary, Linux
starts its comma scan *after that prefix*. For list `abc,abc,ab` and option
`abc,ab`, the original and both cut forms return false. Resuming at the old
token start could return true. The pre-loop option length is computed once;
the cached list byte and bounded comparison state must also survive cuts.
Finite fixture evidence does not settle typed string lifetime, fault behavior
or compiled re-entry.

See [analysis](analysis.md), [measurements](measurements.csv),
[comparisons](cases.csv), [native controls](native.csv),
[boundary examples](selected-cases.csv) and [attempts](attempts.csv).
Compressed raw: `results/proto-option-match-verified-steps-20261012-01/`.

```sh
python3 experiments/proto/archive/loops/option-match-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/option-match-verified-steps/extract.py \
  --raw results/proto-option-match-verified-steps-20261012-01
```
