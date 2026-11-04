# Preserve real entry faults as exact-version feedback

The next32-offer arrival cut hit an actual invalid-opcode fault in compiled
`mutex_spin_on_owner` in **both** switched KVM guests. Neither guest completed
export or successful rollback; neither earns new-link or timing credit.
Whole-image coverage stays **2,230** until a completed retry. One newly failed
function joins the earlier `will_become_orphaned_pgrp` failed version.
[Actual failures](../../archive/experiments/rt-live/image-intake-data/batch-15/runtime-faults.csv),
[exact-object feedback](../../archive/experiments/rt-live/image-intake-data/runtime-failures.csv).

The fault is at JIT offset `0x57`. The captured code saves the native third
argument, reloads it, tests it and executes UD2 on zero. Registers show
`RDX=0`, the legitimate NULL `ww_ctx`; the lock and owner pointers are nonzero.
Linux's original body checks `if (ww_ctx && ...)` before using that context.
The offered lowered IR already contains a terminal NULL guard before the
speculated `ww_acquire_ctx` field GEP, ahead of that source condition. The
prepared final IR retains the same premature guard. Native source, complete
native root/caller disassembly, offered/final IR, BPF disassembly, actual JIT
fault bytes/registers and both full failed serial logs are retained in the
[checked fault archive](../../archive/experiments/rt-live/image-intake-data/batch-15/fault-archive.csv):
`results/rt-image-intake-20261017-01/batch-15/runtime-faults.zip`.
This is a source-control-flow mismatch, not an inferred layout error or a
reason to weaken verifier semantics. No corrected body is claimed.

The existing cold feedback filter withholds an exact failed object hash and
permits a changed object to be checked again. RT recorded this object, retained
both failed attempts under `batch-15/failed1/`, and launched scoped retries
without it. A fatal guest fault cannot be counted as successful journal
rollback. The remaining admission, link and rollback results belong to their
completed retry, not these crashes.

The runner now also records attributable faults automatically for future
runs. [The cold recorder](fault_feedback.py) reads the **first faulting RIP**,
requires an exact offered BPF function name and one unique offered object
hash, then records that version in the existing filter. Parallel cold runs
serialize only index publication. A BPF caller elsewhere in a native fault's
stack is insufficient; different offered versions need an actual JIT-to-object
receipt and remain unattributed if ambiguous. The original guest error is
re-raised, so attribution never turns failure into success. This adds no
ordinary-call instructions and no kernel/verifier/JIT/budget change.

[Seven host replay controls](../../archive/experiments/rt-live/image-intake-data/batch-15/fault-feedback-controls.csv)
run the new recorder against both actual KVM serials, producing one index
entry. Five negative controls—native first RIP, unknown symbol, missing object,
no kernel fault, ambiguous object versions—leave that index unchanged. These
are host postprocessing checks over real execution evidence. The two failed
boots and current retries used the frozen earlier runner and manual invocation;
the new exception handler has not yet been exercised end-to-end by a fresh
faulting guest. Exact new code and the actual replay recipe are in the archive.
No additional deliberate fault boot or timing study was run.

The execution image is the retained four-CPU/2GiB L1 runtime358 image and
original-native oracle used by the arrival series. Its existing extensions,
inherited2,048-subprogram ceiling and1,000,000 processed-instruction limit
remain unchanged. [Arrival identity and scope](image-intake-analysis.md).
The generic source guard-placement repair and a successful differential for
this function remain open; no all-image or general compatibility proof follows.

After `6a3fde124` was pushed, [retirement](../../archive/experiments/rt-live/image-intake-data/batch-15/fault-retirement.csv) removed 9,105 completed failed-launch/raw/code-duplicate files / 696,803,328 allocated bytes across four owned paths. The failed1 raw citation is now historical;the full fault archive and all6,690 current canonical artifact references remain hash-identical. The active retry,its28 offered triples,source units and both images remain. No live reader referenced a removed path;two RT build roots remain below3GiB.
