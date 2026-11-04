# Cutting the real bitmap word loop into steps

**Question.** Can an LLVM cut of `__bitmap_weight` admit finite steps on the
stock verifier without a caller length cap? Which scalar state and captured
arguments must survive until the complete source result is available?

**Setup.** One saved WK body, cut at its single-block loop backedge in C++.
The two loop PHIs become a word index and sum; a returned scalar distinguishes
pending from complete. The original read helper, exits and partial-word mask
remain. Independent step and four-/sixteen-step groups are offered to canonical
stock Linux in KVM. Separate native builds of the original and transformed
LLVM bodies complete 8,197 inputs at all three quanta, including five NULL-tail
controls. Twelve additional cases change the encoded argument record after a
pending return. No whole-image batch runs.

**Result.** Stock KVM admits the primitive and both groups with named independent
successes, at 117/143/263 processed instructions and 6/9/21 total and peak states.
The original still reaches 1,000,001. All 24,591 native comparisons match across
321,468 pending returns. Dropping the count breaks 7,440 cases; resetting the
index prevents completion in 7,936. Changing the encoded argument cell breaks
all 12 staged cases; freezing its original value repairs all 12. The primitive
has 100 BPF slots and zero stack bytes, versus 92 slots/24 bytes for the original.
Initial host API/debug failures remain in [attempts](attempts.csv).

**What it teaches.** A quantum is a return to a caller that retains progress,
not a source completion. An eight-byte scalar cursor excludes the original
arguments and their lifetime. The new finite body does not by itself admit a
compiled re-entry runtime or establish bitmap bounds, pointer authority,
concurrent mutation semantics or whole-source admission.

[Case data](cases.csv), [BTF](btf.csv), [named checks](named-checks.csv),
[shapes](shape.csv), [guests](guests.csv), [selected WK row](wk.csv).
Raw: `results/proto-bitmap-loop-step-20261011/` (compressed and retained).

```sh
python3 experiments/proto/bitmap-loop-step/run.py --out results/<fresh-run>
python3 experiments/proto/bitmap-loop-step/extract.py --raw results/<fresh-run>
```

The selected WK cache, frozen proof driver and canonical image named in
`run.py` must remain available. C++ transforms LLVM and executes the native
controls; libbpf C API loaders are reused from the existing memcmp prototype.
Python only orchestrates and extracts reports. All source is confined to this
prototype; no product rule or verifier change is made. The existing
[step-context](../../../archive/lessons/bounded-step-context-and-cost.md),
[captured-value](../../../archive/lessons/checkpoint-scalar-snapshots.md) and
[debug-scope](../../../archive/lessons/cloned-retained-debug-scopes.md) lessons are updated.
