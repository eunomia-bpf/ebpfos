# Analysis and compiler handoff to U, V, P and WK

The explicit-check hedge gains one independent body: **289/827 versus 151**
in the retained proof control, or 138 additional known bodies. Its remaining
split is 346 rejected, 143 unexamined and 49 uncompiled; 778 compile. Every
original retains a row. The new rule does not resolve every missing fact:
private-pointer origins, lifetime, writable destinations, callback contracts,
missing imports and compiler failures remain separate obligations.
[Counts](counts.csv), [every original](functions.csv), [remaining stops](remaining-stops.csv).

Raw `results/proto-sched-structure-word-checks-20261016-01/` retains the scan,
compiler outputs, failed build attempt, final controls, compressed source
units and all eight KVM transports. This is a focused continuation of the
previous complete scheduler comparison, not a second whole-image batch.
All 778 compiled originals are scanned; two units change, affecting four
linked roots. Before/after preparations all succeed and retain real compiled
providers. Both routes use the same pre-load source write declarations,
including the ten previously derived per-CPU rows. All previous before-form
body statuses reproduce. [Scope](scope.csv), [preparations](preparations.csv),
[fresh loads](loads.csv).

## Exact compiler shape

The previous embedded-word pass follows existing pointer descriptions through
arguments, globals, constant field addresses and loads. It misses a field
whose producer description has disappeared. Here `wakeup_preempt_dl` still
contains a constant source `%struct.task_struct` GEP naming `cpus_mask`,
field 31, byte offset 808. Its runqueue argument and loaded current-task
pointer do not supply the old pass's numeric argument description.

When ordinary producer resolution fails, inspect the GEP's complete source
structure. Require a unique image BTF structure with matching name and full
physical storage layout, then accumulate the original constant GEP offset.
Cache the layout match per LLVM structure. That selects an exact embedded
64-bit scalar word, excluding pointer cells, padding, overlapping fields,
unions, larger arrays and partial accesses. It adds no executable pointer
cast, nonnull promise, trust/lifetime declaration or write permission.
The verifier still checks every actual memory operation normally.
[Pass](check.cpp), [two selected sites](sites.csv).

Immediately before the original eight-byte operation, compare the original
logical word index with zero. On the valid edge, clone the original GEP with
index zero and retain its source pointer and operation, including width,
alignment, volatility, atomicity and metadata. On failure, integer-returning
non-callback interfaces return the preceding −ERANGE bit pattern; other
interfaces use the existing diagnostic terminal operation. This experiment
retains that failure policy. It does not establish source cleanup, Linux
completion or workload equivalence on the failure edge. There is no saved
state, resume entry or fallback call.

For `wakeup_preempt_dl`, the new guard is before the current task's mask
read. It retains the existing NULL checks and the original volatile,
alignment-one load, followed by the original bit selection and scheduler
logic. The function passes its independent global check. Its complete
program then refuses `__resched_curr`: `pointer store: destination is not
writable`. Count one body admission and zero complete-program admissions.
`migration_cpu_stop` also gains a mask guard but still fails earlier at
`R1 type=scalar expected=fp`; no admission or failure advance is assigned.
The other affected roots retain their callback/import failures.
[Changed bodies](changed-bodies.csv), [named evidence](named-checks.csv).

## Instructions and cost

The complete root ELF sequences are extracted by symbol length, including
all local blocks. `wakeup_preempt_dl` grows 217→219 BPF slots;
`migration_cpu_stop` grows 196→199. At the newly fixed mask read, the old
sequence copies the CPU index, shifts by three, masks the byte offset and
adds that variable offset to the task pointer. The checked sequence copies
the index, shifts by six, branches if the word index is zero and uses a
constant offset 808. The failure edge contains the existing two-slot
terminal operation. The byte loads and combines for the alignment-one word
remain. Register allocation and scheduling also move the low-six-bit mask.
An ELF slot delta is not a dynamic instruction count or nanosecond estimate.
[Complete root instruction records](instructions.csv), [sizes](code.csv).

The source-layout discovery itself runs during compilation. It selects the
same `index != 0` guard shape already measured in the
[task-mask load fragment](../../../../../../experiments/proto/archive/performance/sched-record-word-cost/analysis.md): paired
−0.303..+0.625 ns, identical-code variation −0.303..+0.313 ns. We do not repeat
that measured question or assign this fragment price to the full admitted
body. Previous NULL, array, per-CPU and budget measurements retain their
separate scopes. The latest budget fixture is 0..0.625 ns at zero/one
iteration and 32.027..47.852 ns at 64, with identical-code variation reaching
7.457 ns. These are window averages, not individual-call tails or additive
prices for all 289 bodies. No new native comparison, JIT timing or source
scheduler execution occurs here. [Existing cost scopes](cost-scope.csv).

## Controls, identities and limits

All 23 final host controls pass. New controls find the source field through
an undescribed pointer, reject a same-name structure with the wrong complete
layout, and leave pointer fields and partial loads alone. Existing controls
retain escaped-address ordering, multiple actual uses, volatile/atomic
properties, NULL alternatives and second-pass instruction identity.
These test compiler shape, not execution. Four before/after writer compiler
diagnostics derive zero new rows; no additional permission is installed.
[Controls](controls.csv), [writer comparison](writer-summary.csv).

The first final plugin rebuild failed because aggregate initialization
omitted DenseMap's explicit constructor. A controls command then used the
earlier uncached plugin binary. Those initial controls are retained under
`attempts/initial-uncached-pass/` and excluded from final-source evidence.
An explicit constructor fixes the build; the final plugin is rebuilt and
all 23 controls rerun before the all-unit scan and eight KVM attempts.
[Attempts](attempts.csv).

Use frozen WK062409Z/compiler
`fab7fa73a013e09e6e5a2b7946fb80e998873686`, LLVM18.1.3/BPFv4, image SHA256
`4523b5a21be188f8e51102bd6ed6881672ccde8c428040a72018b97042efd21a`,
image BTF `30e391a06231dfe5bf6ee46aaaea9f0346027cc45f8e614d5f73120bdc3442bb`.
The retained diagnostic image includes the approved generic typed-store and
argument rules and historical 2048-function cap. Tested objects have at most
48 functions, below upstream 256. The six verifier instruction-stat records
retain the 1,000,000 limit, maximum 332 processed, zero truncated logs.
Two attempts stop in libbpf at the retained absent import. No checker, JIT,
limit or product change. [Verification scope](verification-scope.csv).

The proof count 151 is retained from the preceding matched control with
NULL/backedge insertion and prototype bounds omitted; the present checked
before count 288 reproduces its predecessor. The 20 earlier typed entry
contracts remain changed only at their own diagnostic roots, and provider
checks with another contract do not replace them. The earlier nonadmitted
`switched_to_fair` proof-formal difference remains documented there. We do
not compare these frozen counts causally with WK's newer compiler/image.

U gets the generic layout-selection rule; V gets the still-independent
pointer and writable-destination obligations; P gets no request for a
checker extension or new native producer. WK gets one frozen own-body
witness, with no whole-image or closed-set gain claimed. More checks do not
repair the 143 unexamined interfaces or 49 compilation exclusions. The
827-body answer and aggregate per-call cost remain incomplete. Canonical
IR/BTF/images and borrowed builds are read in place; this work creates no
own `.build` tree.


After analysis and CSV push `cb3920faa`, the completed raw tree was retired
(4,258 files; 348,319,744 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).
