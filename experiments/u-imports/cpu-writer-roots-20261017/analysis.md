# Per-CPU template evidence at source writes

**The CPU-store regression is fixed. Replaceable-in-place gain: 0;
scheduler linked in place: 271/827, new 0.** No new read fact, original-function
admission, KVM execution or timing is claimed. Acceptance PoCs #1 and #3 remain
open. No whole-image compilation/admission batch was run.

Raw host results: `results/u-cpu-writer-roots-20261017/`. The
[inputs](inputs.csv) identify the same borrowed prepared Linux IR and runtime358
ELF/BTF. A paired read-only writer traversal covers 21,046 retained bodies;
all thirteen baseline hashes match the preceding batch's after tables.
[Continuity](preceding-metadata.csv), [archive](archives.csv).
Canonical IR, BTF and kernel images are not copied.

The existing MOV decoder reports the GS segment, but the field analysis used
its ordinary memory operand without retaining the CPU-template requirement.
The unchanged regression fixture consequently assigned a source field to
`unknown_base`, whose plain `struct state *` parameter does not identify the
selected CPU object. Its baseline suite fails; the corrected tool passes all
21 original controls **without changing their expectations**.

One generic rule now checks that role before assigning the writer. It accepts
an original per-CPU source declaration or matching exposed symbol, or an
immediate per-CPU pointer qualifier on a loaded field/global or source formal
in the matching BTF. A plain pointer, integer address, unresolved selected
base or a tag belonging to a deeper pointer supplies no such evidence.
The existing qualifier predicate is shared with native storage selection;
its function body is byte-identical after extraction to the common header.

The qualifier describes a **type obligation**, not an initialized pointer or
selected instance. Actual stored values and CPU selections retain the existing
L1 checks; every field write still needs its own authority and compatible
pointee/address-space/lifetime. A source array may enumerate permission for its
valid slots while its executable index remains unproved and its writer graph
open. This rule adds no runtime instruction, kernel/verifier change, KOperation,
budget or trusted/non-NULL tag.

A provisional declaration-only check would have withdrawn 183 loading rows
from three VM-stat bodies. The final annotation-aware rule preserves every one
using existing Linux type evidence. The provisional source/commands/tables
remain under `declared-only-probe/`; the adjacent
[recovery extract](provisional-permissions.csv) records every restored row.
The six VM-stat source sites, including `__mod_zone_page_state`, keep their
original behavior and unresolved writer/phase obligations.

The final comparison retains **every loading permission**, scalar permission,
6,838 pointer-value obligations, 2,625 pointer-field records, all 173,418 numeric
writer/initializer observations and every constructor/caller/bound/hint record.
Eleven of thirteen complete tables are byte-identical. Only nine already
unresolved tracing sites in seven bodies stop being described as ordinary
source destinations; their nine unknown effects remain unknown, with a more
conservative machine-effect reason. [Removed sites](removed-sites.csv),
[effects](writer-effects.csv), [table hashes](tables.csv), [counts](counts.csv).
No actual writer is discarded from the unresolved set.

Generated hints remain **0 inferred / 213 Linux annotations / 1 proposal**;
all 3,812 scalar field graphs remain open. Read promotions 0, new annotations 0
(total 1), inserted runtime checks 0. Current-task initialization, alias/native
writers and publication/replacement remain unproved.
[Current task](current-task-field.csv), [VM-stat annotations](vmstat-annotations.csv).
There is no new per-call cost because no runtime code changes.

The unchanged 21-case CPU-store regression suite, 20 new root-selection cases,
10 immediate/deeper qualifier cases, 55 field-fact, 21 pointer-word, 44 field,
16 bulk and 11 hint controls pass. Native storage controls retain six selected
instances across nine source functions, ordinary-pointer/wide-index/mutable-
offset/layout refusals, volatile accesses, unchanged trust tags and stable
repeated output. The shared plugin also builds successfully. These are host
compiler/BTF checks, not guest execution. [Controls](controls.csv),
[paired roots](paired-roots.csv).

[Saved WK stops](saved-stops.csv) remain historical: the seven tracing bodies
still stop at native bindings or an unchecked entry contract; the VM-stat
family is outside the completed prefix. No scheduler-cut member advances.
The earlier scoped hub evidence still leaves `__mod_zone_page_state` at its
nullable formal before the CPU reload and `_prb_read_valid` at nullable/untrusted
descriptor arithmetic; neither was rerun here. Allocator results likewise remain
saved scoped evidence, not complete retry semantics.

The prior 32-name source/authority/private-differential-summary packet is
retained unchanged in `previous-live-handoff/` with [hashes](retained-handoff.csv).
It adds no new links; historical live KVM transcripts remain retired.

After `055d26cb1` reached origin/main, retired the sole build and preceding
pointer-word raw root: **6,174 files / 214,287,555 logical bytes**
(230,862,848 allocated). All 6,110 archive members matched; the pushed archive
SHA was rechecked and inventory fsynced before deletion. Zero U build trees
remain. Current compressed source/tools/metadata/checks, provisional metadata
and unchanged prior source packet are retained. [Inventory](retirement.csv).

## Raw-path retirement after the scheduler step

After64b113d44 reached origin/main, `results/u-cpu-writer-roots-20261017/` was removed. Its complete checked build archive remains byte-identical at `results/u-scheduler-ownership-20261017/prior-cpu-writer-evidence.tar.gz` (SHA256 `66b34279602b1e44f01bccab10ff24519b26c905e00426805053f0dd37668145`), including all13 before/after source tables and frozen tools. The older32-name source/authority/differential handoff is at `results/u-scheduler-ownership-20261017/previous-live-handoff/`. Standalone old raw logs outside that archive are gone; no new execution claim is made. [New inventory](../sized-object-contracts-20261017/retirement.csv).
