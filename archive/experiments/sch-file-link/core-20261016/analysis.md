# Scheduler source files through on-demand linking

**core.c:67/331 linked in place (+1); scheduler144/827;185 functions active
together.** `schedule_preempt_disabled` is the new binding. The other requested
files retain fair.c13/87, rt.c3/42 and deadline.c11/76. [Every file](files.csv)
and [all827 originals](functions.csv) keep the complete denominator. Included
`.c` files use canonical source locations; header-defined bodies belong to
their original compilation unit. No file is complete.

Raw: `results/sch-core-20261016-02/`; the first, incorrectly selected producer
image is retained separately in `results/sch-core-20261016-01/`. These are
focused core.c preparations, not a whole-image batch. Current WK062409 compiler
receipts supply300 compiled core.c bodies;66 already linked entries are kept.
All234 remaining compiled bodies take the existing RT image relocation, typed
storage, native-boundary, C export, closure, entry ABI and entry-site tools.
Twenty emit entry candidates. [Remaining preparation causes](preparation-causes.csv)
retain actual failures rather than inferred verifier verdicts. The file runner
now obtains the producer image from WK's recorded build path by default.

Three owned four-vCPU/2GB KVM guests run native Linux separately, the compiled
switch, and a forced workload failure. Both compiled guests admit/link185
entries in two waves, refuse19 candidates and restore all185 with zero
controller/cold-link errors. [Actual arm counts](arms.csv) and
[entry-byte readbacks](entry-bytes.csv) retain every observation. Native has2
complete workload blocks; compiled24 (2 after the final cohort), forced
failure21 plus a383-byte partial tail. All complete blocks match the native
oracle; the partial tail receives no complete-block credit. [Workload extract](workload.csv).
No kernel fault was reported by the owned transport. Per-function execution
hits, source return/state differentials and per-call timing remain unmeasured.
The existing direct-entry binding, verifier rules and budgets are unchanged.
The borrowed image retains its historical2,048 subprogram cap; this is not
evidence of an upstream256-budget image.

The19 load failures expose7 possibly-NULL native arguments,5 reference/trust
requirements,3 object/type failures,2 pointer-store failures,1 cpumask offset
and1 list/container extent. V: run the existing checked-NULL-use lowering after
late native binding. U/V: retain the exact pointer-store authority and lifetime
obligations. P/SC:18 core compiler refusals still need outside perf bindings;
checked dispatch target membership and source/native layouts remain explicit.
Another28 prepared roots encounter a missing current-task descriptor row in
the relocation table; its producer is separately typed, so adding it to an
untyped descriptor catalog is not a fix. No refusal is suppressed.

The emitted new entry and its owner table are retained under
`results/sch-core-20261016-02/artifacts/`; `current-functions.json.gz` combines
it with RT's184 existing artifacts for the next on-demand switch. The runner
and report extractor are `../prepare.py` and `../review.py`; the latter accepts
the retained compiled guest directory with `--kvm` and adds no execution.
