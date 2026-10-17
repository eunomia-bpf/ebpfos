# Unsorted frequency selection across a loop cut

**Question.** Can the existing LLVM loop split admit Linux
`cpufreq_table_index_unsorted`, preserving best/fallback selection and the
extra table read that breaks equal-distance ties? WK `140427Z` records a
jump-complexity rejection behind **841 overlapping BusyBox paths**. Existing
prototype READMEs contain no measured frequency-table selection. These path
counts do not predict an isolated admission gain. [Selection](priority.csv).

**Setup.** Extract one original function from canonical LLVM 18.1.3 IR in
place. Reuse the parser prototype's [C++ backedge cut](../integer-parser-verified-steps/shape.cpp)
unchanged. Separate native and eBPF four-vCPU KVM guests run private policy
and table objects on the existing Linux 7.1.8 #63 diagnostic image. Native
runs the original body and an observed clone. Source table records occupy
12 bytes, with frequency at offset 8; `policy->freq_table` is at offset 472.
No CPU frequency is changed. Python orchestrates and extracts reports;
C++ transforms LLVM and controls libbpf. Stock verifier/JIT semantics and
budgets are unchanged.

**Result.** Unsplit rejects at **8,193 pending jumps**, after 32,790 processed
instructions. Step/group admit independently at **642/822**, with the
**1,000,000** instruction limit unchanged. **4,536 comparisons** against
2,268 separate-native original calls preserve **234,670 ordered reads**,
complete inputs and every pending read prefix; zero errors. Tests cover
0/1/2/7/17/63/257 records, all three relations, invalid entries, range
exclusion, exact matches, ascending/descending/duplicate tables, fallback
selection and 32-bit wrapping differences. Original WK admission gain is
**zero**. [Measurements](measurements.csv), [comparisons](cases.csv).

## Exact compiler shape for U

Cut the single edge from `cpufreq_table_index_unsorted.bb.18` to `.bb.4`
**after** advancing the pointer by 12 bytes, incrementing the 32-bit index,
and storing the six incoming PHI values. Every nonterminal row takes this
edge, including invalid and excluded frequencies. Save the advanced pointer
and index, both candidate indices and scores, the table base, captured
target/minimum/maximum/relation, and phase. Resume at `.bb.4`, which reads the
advanced record's frequency. The policy's table pointer was sampled before
the loop; resumption must not sample it again. [Boundary](boundaries.csv).

An exact target exits before the pointer/index advance. The end sentinel
`0xfffffffe` also exits without advancing; invalid `0xffffffff` entries
advance normally. Closest selection computes the source's wrapping
32-bit subtraction and signed absolute value (`llvm.abs.i32` with
`is_int_min_poison=false`). On equal distance it reads the **previous best
record's frequency** and replaces the best only if the current frequency is
higher. Do not replace that read by a saved frequency: Linux reads it at the
tie. The two directional relations replace on equal candidate frequencies,
so their final equal-frequency candidate is later, while the first exact
target exits immediately. If no best candidate exists, source selects the
fallback, or returns zero if neither exists. The configured original IR has
no warning call on that final path.

The unchanged conservative record occupies **360 bytes**, with 39 saved
source cells. Its relevant words are:

| Words | Saved values |
|---|---|
| 0–3 | Policy, target, minimum, maximum low 32 bits/relation high 32 bits. |
| 4 / 5 | Phase / completed source index; index remains sentinel while pending. |
| 6–10 | Captured policy, target, minimum, maximum, relation. |
| 11 | Table base, loaded once from the policy. |
| 26 / 27 | Next index / advanced table pointer, stored before pending. |
| 28 / 29 | Fallback index / score. |
| 30 / 31 | Best index / score (absolute difference for closest selection). |
| Other cells | Conservative SSA/PHI temporaries retained by the existing cut. |

[saved-state.csv](saved-state.csv) identifies every word and its emitted
source stores. Phase 0 enters, phase 1 resumes `.bb.4`, phase 2 is complete.
The step returns pending 0, complete 1, invalid 2. The sixteen-call group
returns pending after sixteen finite steps; it imposes no table-length cap.
Done and invalid-phase re-entry preserve all bytes. Native histories recover
**106,587 backedges** and **6,212 tie reads**, exactly matching single-step
pending returns and source access order. [Per-input histories](native-edges.csv).

**What it teaches.** Cutting after the source's candidate merges and cursor
advance removes the complexity failure. Candidate scores are live across
the cut, but closest-mode tie resolution still needs a fresh source read.
The generic spill representation is sufficient without refinement. Private
checked reads establish this control flow on valid fixture objects; source
object typing/lifetime, real caller integration and compiled re-entry remain
open. No product/kernel edit, new KOperation or whole-image run.

[Short analysis](analysis.md), [attempts](attempts.csv), [native results](native.csv).
Compressed raw: `results/proto-cpufreq-unsorted-20261013-preflight/`,
`results/proto-cpufreq-unsorted-20261013-01/` and
`results/proto-cpufreq-unsorted-20261013-02/`; `-02/` is complete.
Image SHA256:
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This existing dirty GCC-built diagnostic image differs from WK's L1 image;
the measurements are scoped prototype results.

```sh
python3 experiments/proto/archive/loops/cpufreq-unsorted-verified-steps/run.py --out results/<fresh-run> --source results/proto-cpufreq-unsorted-20261013-preflight/leaf.bc.gz
python3 experiments/proto/archive/loops/cpufreq-unsorted-verified-steps/extract.py --raw results/<fresh-run>
```

Omit `--source` to select the same function from canonical IR with the
available WK linker; `--linker` selects that executable's path.
