# Measured interval-tree continuation

Raw evidence is `results/proto-interval-tree-search-steps-20261011/`.
One native KVM run compares 3,456 complete interval enumerations, with zero
unexpected failures. The five adjacent CSVs total 228,131 bytes. There are
zero BPF loads, zero BPF executions and no whole-image batch.

The frozen [CORE failure table](../../../../../../experiments/proto/archive/loops/core-verifier-loop-cuts/wk-core-failures.csv)
and [source shapes](../../../../../../experiments/proto/archive/loops/core-verifier-loop-cuts/source-shapes.csv) identify
`vma_interval_tree_iter_first/next` and `anon_vma_interval_tree_iter_first/next`
as interval-tree walks; next has three natural IR loops and first has one,
with no reported constant maximum. That prior WK evidence motivates this
experiment; it supplies no new verdict here. This prototype specializes the
same Linux macro on private interval records, rather than executing the
actual VMA/anon-VMA functions or transforming their saved lowered IR.

## Source and guest

The native image is read in place from
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`. Its measured serial
identity is Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
October 3 23:25:12 UTC; GCC 13.3.0 and GNU Binutils 2.42. The guest runs
with `-enable-kvm`, one vCPU and 1,024 MiB. This is the native test kernel,
not the stock canonical verifier image. [Guest identity](guest.csv) links
the compressed serial and version records.

Headers come from the existing
`results/px3-percpu-context-exclusion-20261010-01/headers-and-build-source.tar.gz`
(source revision `b809cfaaf37b`). The exact macro header is retained as
`interval_tree_generic.h.gz` under this run; its bytes match the current
checkout's header at inspection. The runner builds only this native module,
using a private prepared-header directory and symlinks to existing native
build outputs. It copies no canonical IR, BTF or image and changes no kernel.

The initial host build exits 2 before any guest: the macro also emits a static
`oracle_remove`, which is unused under the build's `-Werror=unused-function`.
Using `static __maybe_unused` for generated helpers resolves this diagnostic
without changing search behavior. That log and first source remain in the
raw root. `corrected/` contains the successful build and sole KVM run.
Modpost also reports missing `MODULE_DESCRIPTION()`; module loading and
unloading both return 0, and no guest warning, Oops or BUG is present.
[Attempts](attempts.csv) retains both stages rather than treating the host
failure as an executed case.

## What was compared

Sizes are 0, 1, 3, 7, 15, 31, 63 and 127; insertion orders are ascending,
descending and `(i * 37) % size`. Patterns are disjoint short intervals,
nested intervals and differing short lengths. Twelve queries cover all
matches, points, partial ranges, absent ranges and unsigned endpoint maxima.
For small trees, one arithmetic query produces reversed endpoints: 72 cases
have `start > last`. They compare the macro's two endpoint predicates as
written, rather than treating the range as empty or establishing a valid VMA
caller contract. The other 3,384 cases have ordered endpoints, all match,
and include 931 changed phase-reset controls. [Summary](summary.csv) keeps
these input categories explicit.
Step budgets are 1, 2, 4 and 8. The same 864 logical inputs are repeated
under these four budgets; the 3,456 comparisons are not independent samples.

Original Linux macro insertion maintains the augmented tree. Before searching,
an independent recursive check verifies parent links, key order, membership
count and exact subtree maximum endpoint, and measures height. Every original
`iter_first`/`iter_next` result is compared against a linear endpoint scan.
The stepped search then compares each returned object pointer directly to
that entire expected sequence, including final exhaustion. Hashes or counts
alone do not decide equivalence. All nodes remain allocated and unchanged;
there is no concurrent writer or RCU experiment.

The continuation has one node pointer, two unsigned-long query endpoints and
a phase: BEGIN, DOWN, RIGHT, UP, CHECK or DONE. Its measured native size is
32 bytes including padding. Each dispatch performs one downward loop visit,
one right-subtree decision, one parent edge, one candidate check or the entry
fast path. UP computes the previous-child comparison before yielding, so
`prev` need not survive the cut. A smaller cut inside that operation would
have another live pointer. Diagnostic counters and expected outputs are
outside the semantic record. After every return the harness relocates this
record and zeroes its old storage. Pending is distinct from a match and from
a completed absence; it never substitutes a Linux return value.

## Results and cost

| Budget (phase actions) | Calls | Pending returns | Changed phase-reset controls | Stalled controls |
|---|---:|---:|---:|---:|
| 1 | 33,990 | 24,018 | 449 | 449 |
| 2 | 19,551 | 9,579 | 293 | 0 |
| 4 | 11,895 | 1,923 | 160 | 0 |
| 8 | 10,099 | 127 | 32 | 0 |

All budgets produce identical per-input phase-action counts, branch-family
counts and complete match sequences. Total work is 135,960 phase actions and
36,432 returned intervals, counting the four budget variants. Every call
respects its work budget. The [matrix](matrix.csv) groups counts by size and
budget; [cases](cases.csv) retains every query and negative-control outcome.

A 127-node permuted disjoint tree, height eight, returns all 127 intervals
in 453 phase actions. That total includes many Linux next calls, so it is
not a bound on a single source call. The largest single first/next segment
uses 32 actions in a height-twelve descending nested tree, query [507,507].
Actions include right checks and candidate checks as well as traversed edges.
These finite measurements neither prove a universal height bound nor show
that a source tree walk is nonterminating. They describe control/state and
re-entry work, not emitted instructions, proof states or cycles. Copying and
zeroing 32 bytes is harness instrumentation, not a required runtime protocol.

The negative control retains the node and endpoints but replaces UP with
RIGHT on pending re-entry. It changes 934 cases; 449 stall and 485 mismatch
the sequence. In total 964 cases execute at least one reset, so 30 affected
cuts happen to retain the answer. A watchdog after `32 * size + 1,024` calls
only diagnoses a stuck test; exhaustion is never reported as successful
Linux completion. No such watchdog fires in a correct comparison.

## What this leaves open

The source's augmented-maximum invariant guarantees a right child on one
downward edge where the macro has no NULL check. Typed field identity and
nullability do not by themselves prove that relational fact. Preserving the
tree's source construction and reader discipline is necessary; this test
does not authorize an annotation, extra source guard or verifier exception.

The useful compiler constraint is a saved control position plus precisely
the values live at each cut, including the typed node and query. These native
controls establish the measured state machine's fidelity on immutable private
trees. A generic C++ LLVM transformation, verified pointer-state transport,
unchanged-limit stock admission, source locking/lifetime and compiled
runtime re-entry remain unmeasured. No WK gain is claimed.

Both work directories are archived with the raw logs, module and source.
Compressed raw remains retained; scratch duplicates may retire only after
this analysis and its CSV extracts are pushed and byte-matched to those
archives.
