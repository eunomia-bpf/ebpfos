# Keep concrete field offsets in the component binding test

Question: does the minimal-component assertion accept the binding metadata that
caused the reported central-test failure while still checking the actual field
locations?

Setup: the maintainer's focused pytest command and central test environment,
Clang/LLVM 18, and the existing minimal-component source, reader and packager.
The reported central run predates `ef22577cfa7`, which changed the stale whole-row
comparisons to select the expected identity fields. Current main already
contains that correction. This follow-up includes `bit_offset` in those selected
fields and checks the original table's first and second method locations.
Additional binding metadata can still be retained without breaking the test.
There is no reader, kernel, compiler or runtime change.

The execution regression uses the retained Linux 7.1.8 LINK kernel and existing
freshly prepared original ext4, Unix stream and fair-scheduler Source image.
The existing per-view transaction runs with a Native namespace/cgroup peer,
shared objects and Native text, and rollback. The retained kernel and trusted
Source scope have the same limitations recorded in the scoped-caller PoC.

| Focused check | Result | Raw evidence |
|---|---|---|
| Maintainer's exact single-test command | Pass | `results/autobind-l9/central-binding-offset/reported-unit.log` |
| Same unit with the retained scoped reader | Pass | `results/autobind-l9/central-binding-offset/focused-unit.log` |
| Real Source dispatch, Native peer and rollback | Pass | `results/autobind-l9/central-binding-offset/dispatch-kvm/source_dispatch` |

Limits: the old central failure is supplied evidence, not reproduced against a
historical checkout. The new assertions test the existing metadata contract;
no new binding mechanism or static admission is established. This is a focused
regression check, not a full-suite, coverage or performance result. Inherited
entry-reservation work is unchanged.

Conclusion: the test now checks source identities and concrete field offsets
without assuming that binding rows contain no other metadata. The reported
schema mismatch is handled, and the focused unit and real dispatch regression
pass. Complete automatic late binding remains in progress.
