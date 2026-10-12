# Retain caller values while real callees yield

**Question.** Can `parse_option_str` retain its live values while real `strlen`
and `strncmp` callees yield and return, with each function verified separately?

**Setup.** A C++ LLVM pass clones each real callee into a record-based step.
It replaces an ordinary call with child initialization, polling and result
reconstruction, then cuts the caller's source and polling backedges. Child
record addresses are reconstructed from the caller argument within each block.
Compare an inlined single-step control with separate single steps and sixteen
caller-step groups. Separate native Linux and stock-verifier/JIT KVM guests
run 1,471 inputs per form, logging all reads and source-call argument tuples.
Only this three-function closure is extracted.

**Result.** Final parent and both children receive named independent checks,
with unchanged limits. The sixteen-call group also verifies independently.

| Form | Record bytes | Processed instructions | BPF slots | JIT bytes |
|---|---:|---:|---:|---:|
| Inlined, one step | 360 | 497 | 324 | 1,823 |
| Separate, one caller step | 512 | 633 | 463 | 2,595 |
| Separate, sixteen caller steps | 512 | 704 | 526 | 2,880 |

The separate record contains 240 caller bytes, 80 `strlen` bytes and 192
`strncmp` bytes. All **4,413 final comparisons** preserve results, both arrays,
**1,104,111 ordered reads** and **60,516 source-call argument tuples**, zero errors.
Each separate form performs 83,421 length-step and 60,339 comparison-step
pending returns. Caller pending counts remain equal to the inlined control.
The longest case keeps source progress through 24,572 single-step yields.

Three attempts are retained: an incomplete controller link stopped before
any guest; hidden child visibility then passed execution but lacked independent
child checks; the public-visibility repair passes both. Its executable sections
and all 4,413 case rows equal the caller-context run. An additional 4,413
comparisons therefore pass in that diagnostic run too.

**What it teaches.** A polling loop can carry an ordinary call through suspension
without merging caller and callee bodies. Separate child records cost storage
and code here. Public ELF visibility is needed as well as global BTF to obtain
the intended verification boundary. Finite matching cases leave typed string
lifetime, faults and compiled re-entry open; no cycle saving is measured.

[Analysis](analysis.md), [measurements](measurements.csv), [execution](execution.csv),
[inlined cases](variant-1-cases.csv), [separate one](variant-101-cases.csv),
[separate sixteen](variant-116-cases.csv), [native controls](native.csv),
[argument examples](selected-calls.csv), [record layout](frame-layout.csv),
[interfaces](functions.csv), [BTF fields](btf-fields.csv),
[visibility](visibility.csv), [caller-context measurements](caller-context-measurements.csv),
[shared bodies](shared-bodies.csv), [code comparison](code-comparison.csv),
[attempts](attempts.csv). Compressed raw:
`results/proto-continuation-caller-callee-20261012-{01,02,03}/`.

```sh
python3 experiments/proto/continuation-caller-callee/run.py --out results/<fresh-run>
python3 experiments/proto/continuation-caller-callee/extract.py \
  --raw results/proto-continuation-caller-callee-20261012-03 \
  --failed results/proto-continuation-caller-callee-20261012-01 \
  --caller-context results/proto-continuation-caller-callee-20261012-02
```

Next compiler question: does a failed child resume propagate its status without
committing a source result or completion phase in the caller?
