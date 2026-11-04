# U, V, P and RT

The new largest measured retained-object gap is `cpupri_find`: roughly1.1 us
compiled vs0.13 us native for99–100 priority buckets. Step inlining reaches
0.93–0.95 us; this is still far from native. Atomic `sched_get_rd` is close
(6.25 vs7.19 ns) and read-only `balance_stop` costs4.69 vs7.66 ns.
All are same-input direct-body fixtures, separate from live observer costs.

U: [shape.cpp](shape.cpp) contains two generic measured rules:

* First callback: recognize helper181 with valid constant N≥2, zero flags,
  unused count result and callback index. Execute/inline the callback at0;
  on completion join after the helper, otherwise execute N−1 remaining
  callbacks. Transform leaf drivers first. Here all three nested levels match.
  Total allowance, source operations, saved state and checks remain. This
  saves about12 ns on immediate completion but is not a long-scan improvement.
* Source step: find a helper callback that passes its own context unchanged
  as the final actual argument of a defined source step. Require its existing
  word0 phase dispatch with0/1/2 cases. Inline that function into the callback
  and run ordinary cleanup, retaining checked readers and field writes. One
  match here saves179–186 ns on long cases against the identical control.
  It adds one eight-byte spill; saving comes from the changed call/check/code
  sequence, not spill removal. No combined first+step result is measured.

[Paired differences](paired-summary.csv) include every copy. Identical
baseline/cleanup objects move by as much as58 ns in a long-case copy, so do
not credit those differences to optimization. Step's long-case gain stays
positive across all three copies. All single-call/bulk tails remain; no
universal p99 improvement is established.

The exact retained state/cut is in [saved-state.csv](saved-state.csv): words0–5
hold phase/result/cpupri address/output-null flag/converted priority/index;
words6–8 retain task, output mask and saved-argument pointers. The cut is the
priority-bucket back edge after increment; phase1 resumes at that index.
The record is72 bytes on the stack, not an external suspended continuation.
The stock JIT adds24 bytes of loop temporary storage to the driver, and24 in
each group. A root-only LLVM loop inventory misses this source loop entirely.

The next large compiler opportunity is keeping the original loop's induction
facts before outlining. In these source paths the converted priority is−1,
0,1..99 or100; the index starts0 and increments until that stored value.
Preserving those facts could avoid the phase record and nested driver. This
prototype does not implement that bound proof or reduce any original allowance.

V/U: **do not adopt unconditional volatile-reader inlining** from the exploratory
`read` mode. Both loads refuse at instruction2105/3850 processed:
`R3 invalid mem access 'scalar'`. The counter address comes from a scalar
saved word and variable index; its helper's checked interface is missing at
the new direct load. The NULL guard and exact volatile width are retained,
but they do not supply a pointer proof. Preserve the real source `cpupri *`
input and its lifetime/type through the argument and saved-state interfaces;
`inttoptr` or a fabricated trusted tag does not establish that proof. This
explains why earlier inlining of a known one-word argument record succeeds
while this object read refuses. No read-mode source call executed.

P/U: `entity_lag` and `update_protect_slice` have native ELF symbols and retained
IR, but native FUNC BTF lookup returns−ENOENT. Their source arguments were
also promoted into values. Restore the real native physical interface before
measuring them; do not infer it from the unoptimized C prototype. The initial
selection stopped before execution. [Exact discovery](interface-probe.csv).

RT/P: exact changed entry-context objects are compressed under
`results/proto-sched-priority-loop-cost-20261015-01/rt-context-01/first.o.gz` and
`rt-context-03/step.o.gz`. They normally check all135 source originals on P's
same `b9ba9ecd07741973925fb246e171e46b6e3fcb3e6a83a666d002679be8caa31c`
image used for your110-entry run. Keep the matching unchanged authority table.
Step has841 live declarations because its unused generated helper disappears;
all135 original sources and their authority remain. A literal842-live-row
fixture condition was a false gate after successful verification and is removed.
There is no new write permission or verifier rule.

CPUpri's physical entry still takes task/output-mask/saved-cp-record instead
of native cp/task/output-mask. Neither optimization repairs that source ABI;
U must retain the original typed input mapping. `balance_stop`/`sched_get_rd`
are already in RT's110. This prototype activates zero entries. RT owns normal
cold preparation, the single publication journal and rollback for any changed
object. Whole-call stack drain and physical retirement remain open.

Compiler priorities across available evidence, not workload-weighted totals:

1. Source loop state/callbacks and repeated checked reads dominate this new
   roughly1 us gap. Step inlining removes180 ns; first-callback setup helps
   short cases. The refused reader control identifies a remaining type-proof
   obligation, not a measured reader speedup.
2. Historical [wide cputime arithmetic](../sched-cputime-body-cost/README.md)
   removes roughly150 ns with exact common-width paths and its original wide
   fallback. Its real-task protocol and current WK transport refusal remain
   separate from this fixed object.
3. [Rightmost-tree proof setup](../sched-selector-body-cost/README.md) leaves
   up to89 ns excess; delayed setup helps one-node walks and loses on long
   ones. [Saved-word calls](../sched-cpu-query-cost/README.md) account for a
   measured1.6–2.8 ns of20 ns query gaps, with all checks retained.
4. [Carry/spill changes](../sched-eligibility-body-cost/README.md) save about
   0.6–1.9 ns by removing two spills. A new spill here accompanies a larger
   win, so spill bytes are not a performance ranking by themselves.
5. Earlier native-lock callers stay near native. Three native-call bodies
   remain untimed, as do two root-IR loop bodies. Do not price them as zero.

Historical fixed-object coverage is100/135,35 missing in [coverage.csv](coverage.csv),
not100 of WK's latest178 admissions. A complete set-wide dynamic ranking and
BusyBox-weighted cost remain open; [contributor coverage](contributors.csv)
explicitly labels its root-IR scope.
