# Resume the process-group walk after its source short circuits

**Question.** Can the unchanged generic loop cut admit Linux
`will_become_orphaned_pgrp`, preserving its ignored-task, exited-thread-group
and init-parent skips before the parent group/session test? WK `140427Z`
records this loop-bound failure on **841 overlapping BusyBox paths**.
No existing prototype README measures this function. [Selection](priority.csv).

**Setup.** Extract the original canonical LLVM 18.1.3 body. All its source
helpers are already inlined; there is no external callee or selected assembly.
Reuse the parser's [C++ cut](../integer-parser-verified-steps/shape.cpp) unchanged.
Separate four-vCPU, 1-GiB native/eBPF KVM guests execute 2,307 plans: groups
through 257 tasks; first/middle/last qualifying parents; ignored witnesses;
five exit-state values, five signed exit-signal values and five parent TGIDs;
empty/nonempty thread groups; equal/different parent groups and sessions;
NULL/empty groups; and deliberately NULL fields hidden by source short circuits.
Original and observed native results match an independent process-group model.
Original task, signal and PID layouts are retained, with linked tasks placed
at scattered addresses. All source bytes are checked for preservation.

**Result.** Unsplit rejects its loop at instruction 28 after 200 processed
instructions. Step and grouped form admit independently with the instruction
limit unchanged at 1,000,000. All **4,614 compiled comparisons** preserve results,
**242,502 ordered reads** and complete source bytes, zero errors. Each pending
prefix matches native with the result sentinel unpublished. Done and invalid
phases leave all storage unchanged.

| Calls per entry | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 219 / 1,153 | 307 / 22 | 16,649 |
| 16 | 282 / 1,438 | 361 / 30 | 1,020 |

Both retain nine conservative full-width spills in a 120-byte record. The
encoding is unchanged. The private map also holds original-layout source
objects and ordered observations. No timing improvement is inferred.

**What it teaches.** The cut is after the next PID link is read and converted
to its containing task, and after both original NULL checks. Resumption starts
with the next task's ignored-task comparison. It must not repeat the previous
task's predicate reads or its link read. Source short circuits also preserve
which pointer fields remain unread: an ignored task needs neither exit nor
parent fields; an exited empty leader needs no parent; an init parent needs
no parent signal; a parent in the same group needs no session comparison.

## Exact compiler shape for U

There is one conditional backedge in the retained `PRE_CUT` listing:

| Phase | Taken edge | Saved source state | Resumption |
|---:|---|---|---|
| 1 | `will_become_orphaned_pgrp.bb.9` → `will_become_orphaned_pgrp.bb.2` | `%72` is the already loaded next PID link; `%74` is its containing task after subtracting 1,240 bytes. Both original NULL checks passed. Assign `%74` to task PHI `%16`; preserve original process group `%3` and ignored task `%6`. | Compare that saved next task with the ignored task, then follow the original exit-state, signed exit-signal, thread-group, init-parent, group and session gates. Do not re-read the preceding task's next link. |

Entry captures the group and ignored task. A NULL group completes 1 without
any source read. Otherwise `pid.tasks[PIDTYPE_PGID]` supplies the first link;
subtracting the embedded `pid_links[PIDTYPE_PGID]` offset supplies the first
task. The source checks both link and containing-task NULL before the header.
The header compares the current task with the ignored task before reading
`exit_state`. If exiting, `exit_signal >= 0` is a **signed 32-bit** leader test;
only leaders read the signal pointer and `thread_node.next` to test emptiness.
An exiting empty leader skips the parent predicates. Other tasks sample
`real_parent`, read its TGID, and skip init (TGID 1). They then sample the
parent's signal and group. Equal groups skip session reads. Unequal groups
compare the parent's session with the current task's session; equality returns
0 immediately, before reading this task's next link. Every other route reaches
`bb.9`. Its terminal NULL checks complete 1 rather than pending.

The shared cut stores predecessor PHI values before pending. The exact saved
cells, using `PRE_CUT` value numbers, are:

| Record word | Saved value |
|---:|---|
| 6 / 7 | Original process group `%3`; original ignored task `%6`. |
| 8 | First containing task `%13`. |
| 9 / 10 | Sampled parent `%41`; sampled parent signal `%50`. |
| 11 | Already advanced next containing task `%74`. |
| 12 / 13 | Current-task PHI `%16`; final integer-result PHI `%77`. |
| 14 | Cross-block copy of the demoted current-task PHI, preserving the task used by predicate blocks and next-link advancement. |

The sampled parent cells are conservative cross-block spills, not values
that justify skipping a future task's parent reads. Every resumed task follows
its own original predicates. Words 0–1 hold initial arguments; word 4 selects
entry (0), the saved header (1), or complete (2). Word 5 publishes the original
integer result only at `will_become_orphaned_pgrp.bb.10`. Status is pending 0,
complete 1, invalid phase/null record 2. The wrapper calls at most sixteen
finite steps and stops on completion; it imposes no traversal-length cap.
An independent native-history parser recovers **16,649 taken backedges** and
reproduces both forms' pending counts. A 257-task complete walk returns pending
256 times in the single-step form. [Boundary](boundaries.csv).

Source layout checks cover 128-byte `pid` (`tasks` 48), 2,368-byte `task_struct`
(`exit_state` 1000, `exit_signal` 1008, `tgid` 1108, `real_parent` 1112,
`pid_links` 1208, `thread_node` 1272, `signal` 1488), 720-byte `signal_struct`
(`thread_head` 16, `pids` 136), and 16-byte links. The process-group link is at
`pid_links + 2*16 = 1240`; signal group/session entries are at 152/160. Pointer
reads normalize between native addresses and private eBPF source objects.

[Analysis](analysis.md), [measurements](measurements.csv), [coverage](coverage.csv),
[comparisons](cases.csv), [attempts](attempts.csv). Successful compressed raw:
`results/proto-orphaned-group-20261013-02/`. The earlier scoped inspection and
controller-build failure remain compressed under `...-inspect-20261013/` and
`...-20261013-01/`; neither ran KVM.

The existing #63 dirty diagnostic image has SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`;
its verifier/JIT semantics and budgets are unchanged. WK uses its recorded L1
context. Private checked reads leave task-list locking/RCU lifetime, concurrent
exit/reparenting, typed authority and same-context compiled re-entry open.
NULL hidden fields and extreme integer values are source diagnostics, not
live-task validity claims. No product edit, original WK gain, native-set entry,
KOperation or whole-image batch.

```sh
python3 experiments/proto/archive/loops/orphaned-group-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/orphaned-group-verified-steps/extract.py --raw results/<fresh-run>
```

`--source` accepts the retained compressed scope; `--wk-report` selects a
completed ranking report. Canonical IR, libbpf and image are read in place.
C++ transforms LLVM and controls libbpf; Python orchestrates and reports.
