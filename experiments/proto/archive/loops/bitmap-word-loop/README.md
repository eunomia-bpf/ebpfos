# Bitmap word-loop bounds

**Question.** Is the real `_find_next_bit` word-index loop rejected because its
shape needs changing, or can a caller's bounded bit extent admit it unchanged?

**Setup.** Six load-only controls use one saved WK-lowered Linux body, LLVM
18.1.3/BPF v3 and canonical stock Linux 7.1.8 #10 in one-vCPU KVM. Linkage and
caller `nbits` vary; `start` stays unrestricted. Two bounded static controls
also use ordinary induction-variable cleanup or eight-visit unfolding.
No entry is attached or executed; no whole-image batch runs.

**Result.** The two globals and unbounded static body reject for an infinite
loop after 243–255 processed instructions. Bounded static admits with the
unchanged 110-slot body, 344 processed instructions and 28 states. Ordinary
cleanup emits the same body and proof counts. Unfolding admits at 220 slots,
340 processed instructions and 28 states; stack falls from 16 to 8 bytes.

**What it teaches.** This loop shape is tractable when the caller supplies
`nbits` in 0–512. Its existing `start < nbits` branch handles an unrestricted
start. Unfolding is unnecessary for that contract and doubles emitted body
size. The same caller range does not reach independent global verification.
The synthetic extent is not an all-caller/source-object proof or a product fix.

[Analysis](analysis.md), [admission](admission.csv), [loop shapes](shape.csv),
[BTF linkage](btf.csv), [attempts](attempts.csv), [guest](guest.csv),
[saved WK row](wk.csv). Raw: `results/proto-bitmap-word-loop-20261011/`;
`retry/` contains the one KVM run. Failed host construction remains compressed.
The existing [caller-bound lesson](../../../../../archive/lessons/px2-global-loop-caller-bounds.md)
and [exit-PHI lesson](../../../../../archive/lessons/checkpoint-exit-phi.md) are updated.

```sh
python3 experiments/proto/archive/loops/bitmap-word-loop/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/bitmap-word-loop/extract.py --raw results/<fresh-run>
```

The saved selected unit and driver named in `run.py` must remain available.
The C++ files transform LLVM or report/load objects; Python only orchestrates
and extracts tables. The current helper contains the host PHI repair.
