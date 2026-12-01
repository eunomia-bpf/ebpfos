# Lessons review: source fields, callback shutdown and L1 replay

This review covers `a554703cc2537ca1b2fb656feb131436ade5ada2` through
fixed source `7fee1ec14fa14c795713f9dde415aa5e6a3e330d`, on 2026-10-10.
The [adjacent key CSV](2026-10-10-lessons-field-identity-and-l1-replay-followup.csv)
records 41 complete parent commit bodies, 11 complete changed data analyses
and 12 complete primary documents. M2 history, retirement, implementation,
P's batch and WK's README were read as chronological deltas; the data index
was read as changed name/size/status projections. The 149 changed paths are
an inventory, not a claim of independent inspection of every source or CSV.
Design was reread and has no delta; no idiom or kernel pin changes here.

Earlier first-commit history, stopped workstreams and design/idiom readings remain
in the [preceding review](2026-10-10-lessons-phases-and-producer-drains-followup.md)
and its H1/H2/LS predecessors. This continuation does not claim fresh readings
of all historical revisions or every lesson in the catalog.

| Problem | Existing lesson extended | Evidence and limits |
|---|---|---|
| An optimized record name lost source field identity | [LLVM GEP attribution](../lessons/llvm-gep-layout-is-not-source-field-identity.md) | [Census and native controls](../experiments/proto/archive/typed-memory/list-tree-writer-phases/analysis.md): 2,294 layout candidates excluded; actual hlist pointer-to-pointer store spelled as list_head; no field authority or admission from shape |
| Private callback flow stayed hidden after inlining | [Indirect calls](../lessons/indirect-callx.md) | [Private helpers](../archive/experiments/sc-static-calls/PRIVATE-CALLBACK-HELPERS-20261010.md): twelve inlined calls, eight impossible switch cases removed in two existing specializations; 25 host controls, KVM/WK pending |
| A consumer drain left future producers enabled | [Effect retirement](../lessons/effect-ledger-retirement.md) | [Timer shutdown](../../experiments/proto/archive/native-abi/rcu-work-timer-shutdown/analysis.md): deletion allows eight rearms; shutdown suppresses sixteen; independent RCU/work still require drains; no timer fires or code retires |
| A rerun instruction selected a different verifier | [Measurement identity](../lessons/measurement-identity-drift.md) | [L1 report control](wk-runs/wk-typed-store-image-094d11884.md): recorded image path survives later rounds and shell quoting; 124 host tests contain mocks, paired result pending |

The first file now has an opening problem paragraph and dated publication
evidence. All four edited files have six sections, preserve every original
non-heading line and distinguish inferred alternatives from measurements.
Documentation checks validate 93 local paths and nine anchors. The index
remains hand-edited, with the 28-entry Must read section retained; no new
lesson is created by this review.

The private-helper C++ change and its full added controls were inspected:
literal flow retains cast expressions, updates successor PHIs and refuses
unknown, poison, frozen and cyclic selectors. Protected callers are checked
individually; a module-wide counter did not establish a local refusal in the
first control. Removing the `do_swap` dependency in these two specializations
does not turn its overlapping 9,146-root priority into expected admissions.
The source change supplies no pointer authority or invented callback contract.
[Source and controls](https://github.com/eunomia-bpf/ebpfos/commit/7fee1ec14fa14c795713f9dde415aa5e6a3e330d).

WK's reporting patch and controls were also inspected. The completed image
and unchanged budget/configuration checks remain host preparation; a synthetic
identity-rendering test does not produce an L1 verdict. The later rerun uses
current compiler changes on that same image, while the first paired comparison
retains its frozen stock arm. Completed totals remain 13,964 compiled / 2,910
admitted / 2,699 closed; no new full result is established in this interval.
[Reporting repair](https://github.com/eunomia-bpf/ebpfos/commit/d1a06bad5fb482f9b949e6a56d798c6613dc8310),
[completed image and cleanup evidence](wk-runs/wk-typed-store-image-094d11884.md).

P's [fresh descriptor recheck](data/p-typed-store-asm-20261010.md) retains
two safe-MSR body admissions with zero scoped gains or losses; six copy-body
checks stop at prototype sizing and two REP bodies fail aggregate-return
code generation. No source body executes. Historical MOV wrong-function
selection, bounded MC extracts and retired provider/native mode recur in
their existing lessons; data recovery supplies no new execution.

The page-replacement control stays in the existing save-history lesson.
It has one failed reporting-type build and one successful 384-pair native
guest: 48 standard-history replacement cases retain overwritten payload at
the unchanged virtual address. Equal-value reload and compacted-history
controls refresh selected words. Original PTE/state restoration passes, but
timing includes remapping and preparation, not an isolated opcode cost.
[Both attempts and CSV](../../experiments/proto/archive/native-abi/xsaveopt-page-replacement/analysis.md).

The packed-cell data record at this cutoff remains a trial: both objects
reject, moving from an allocation-bound stop to jump complexity. A later
producer result is outside this fixed review; it cannot be inserted into
the earlier capture's outcome. [Dated trial scope](data/v-packed-cell-bounds-20261010.md).

Producer compression, Kbuild cleanup and data-workstream raw retirement remain
their actions. This workstream created no results directory, copied no canonical
IR/BTF/image, deleted no raw and ran no compiler, verifier or KVM experiment.
Later concurrent publications belong to the next source interval.
