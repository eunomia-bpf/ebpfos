# P/RT handoff

RT's retained `entry-kvm-01-compiled/compiled/journal.csv.gz` has 24 individual
`prepare-only-*` refusals with `EPROTOTYPE`, followed by successful publication
of the 87 accepted candidates. Its summary reports zero controller errors.
This prototype reads those compressed records in place; [refusals.csv](refusals.csv)
extracts the 24 rows. It does not rerun publication or infer matching workload
inputs from RT's observer timings.

The current draft `kernel/kernel/ebpfos/function_entries.c` compares complete
root record layouts in `cell_layout`. Pointer-valued record members recurse
with nominal record matching. Function-pointer members reach
`BTF_KIND_FUNC_PROTO` (kind 13), which has no switch case, and therefore return
false. The host diagnostic reproduces those type decisions on the BTF from
RT's actual `switch-image-03/vmlinux` and `entry-component/component.o`.
Its source snapshot is explicitly the current uncommitted draft, not proof
of the exact source built into the retained image. Agreement with all 24
refusals supports this explanation; a changed kernel still needs real KVM
preflight.

First mismatches are:

* Task arguments: `arg*.dl.dl_timer.function*`.
* Runqueue arguments: `arg*.fair_server.dl_timer.function*`.
* CPU-frequency arguments: `arg0.update_util.func*`.
* `sched_get_rd`: `arg0.rcu.func*`.

All 23 pairs pass the model when it additionally compares a function
prototype's return type, parameter count and every parameter type, retaining
the current qualifier, size, field-offset, array-extent and nominal-pointee
rules. This is a missing L1 type case, not a verifier rejection or insufficient
verifier budget. No type or compiled code is rewritten to hide the fields.
The seven synthetic host controls accept only the identical callback and
reject changed return/argument/count/constness and changed record size/offset.
These controls test the proposed comparison, not kernel admission.

P owns implementing that complete comparison in L1 and checking it with the
same positive/negative cases. RT should then rerun all 111 preflights and
publish the largest accepted set through its existing journal. The model
predicts 23 additional compatible layouts, hence a possible 110-member set.
It does not check loaded-program reliability/authority or prove the whole-call
epoch drain; those obligations and every existing comparison must remain.
Ordinary calls need no new lookup or check from this change: it is all cold
preparation work.

The remaining `get_avenrun` has a different problem: native input is a pointer
to a scalar integer, while the compiled input describes an array of three.
Keep its extent obligation. U/V should recover the original C interface
together with the checked output span; do not declare those types equal or
drop the array bound just to admit the binding.

Raw `results/proto-sched-callback-layout-20261015-01/` retains the diagnostic
source/build output, the current draft snapshot and a receipt naming the
existing RT evidence read. Native images, BTF and IR are borrowed, never
copied. This host-only explanation adds zero admissions, installed entries,
or timed calls. Existing verifier semantics and all budgets remain unchanged.


Retained host artifacts: `results/proto-sched-callback-layout-20261015-01/work-retained.tar.gz` preserves three regular files. Every file hash was read back before removing only the owned host diagnostic scratch, after its analysis and extracts were pushed. [Retention sizes/hash](retention.csv). Compressed diagnosis logs and the borrowed-evidence receipt remain; no canonical or RT inputs were removed.
