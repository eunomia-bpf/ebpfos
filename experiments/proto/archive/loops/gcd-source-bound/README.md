# Source-bounded binary GCD and verification boundaries

**Question.** Does a source-derived bound admit Linux's rejected binary GCD
loop when unfolded? Does separately verifying its repeated scalar shift-count
calculation reduce proof work enough?

**Setup.** One saved WK `gcd` body. C++ LLVM controls retain the complete
source, freeze the efficient-FFS branch, unfold that branch for 65 visits,
outline three scalar slices, or combine outlining and unfolding. A separate
native KVM run compares both complete-source branches and the four fast-branch
forms with a standard-library GCD reference on 112,257 input pairs. Five stock KVM
loads keep verifier semantics and budgets unchanged; no BPF entry executes.

**Result.** Unfolding admits the fast branch at 140,841 processed instructions;
outlining then unfolding admits at 2,385. Their complete loaded texts are
4,553 and 982 slots. The original, fast-only and outlining-only controls
still reject as infinite. Both admitted roots have named independent
successes; the combined object also verifies all three helpers independently.
All 673,542 corrected native comparisons match.
The reference binary algorithm reaches 63 header visits; a deliberately
four-visit unfolding returns wrong answers on 12,360 pairs. An earlier KVM
run exposed an exit-value cloning bug in 18,581 pairs, retained in
[failed-native](failed-native.csv) and [examples](failed-examples.csv).

**What it teaches.** A source-derived bound plus reusable scalar calculations
can make this branch tractable under unchanged limits. Outlining alone leaves
the source loop unresolved. An unfolded exit must use the value from its actual
visit; LLVM-valid IR can still return the first visit's value. Freezing one
static-key alternative is a diagnostic premise, not complete-source admission
or a product decision. The compiler still needs automatic bound recognition
and preservation of both source alternatives.

Raw: `results/proto-gcd-source-bound-20261011/`, compressed and retained.
Fourteen adjacent CSVs (37,184 bytes) retain counts, verdicts, selected inputs,
loop shapes, function sizes, named independent checks and failed attempts. No whole-image
batch, timing study, product edit, native callee in BPF or verifier change.

```sh
python3 experiments/proto/archive/loops/gcd-source-bound/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/gcd-source-bound/extract.py --raw results/<fresh-run>
```

The saved WK cache, frozen diagnostic driver and canonical stock image named
in `run.py` must remain available. C++ performs the transformations and native
controls; Python orchestrates and extracts. Existing libbpf C API loaders and
KVM transport are captured in raw. An interrupted stock transfer is retained
separately;
`resume.py --raw <same-run>` reloads only saved objects with a fresh label.
Canonical IR, BTF and images are read in place.

Existing [proof-work](../../../../../archive/lessons/px2-loop-proof-work.md),
[exit-PHI](../../../../../archive/lessons/checkpoint-exit-phi.md),
[LLVM mutation](../../../../../archive/lessons/llvm-metadata-operands-are-not-mutable-range.md)
and [interrupted-run](../../../../../archive/lessons/unrecorded-orchestrator-termination.md)
lessons are updated with this evidence.
