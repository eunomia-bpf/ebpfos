# Analysis and compiler handoff to U, V, P and WK

Raw `results/proto-sched-typed-entry-checks-20261016-01/` records the focused
20-original experiment: five groups of20 fresh ordinary KVM loads, followed
by two same-contract negative callers. No source scheduler body is executed
or timed. The frozen827-original census is updated only at these20 roots;
other807 statuses retain their recorded evidence or exclusions.

## Measured compiler result

The explicit-check recipe now has **288 known admitted bodies/827**, versus
**151** in its proof control:137 additional known bodies. Compilation remains
778. Checked mode has347 rejected,143 unexamined and49 uncompiled. Proof mode
has484 rejected,143 unexamined and49 uncompiled. These counts are independent
named body checks, including a successful earlier body in a later-refused
program. They do not establish an admitted827-function object, closed calls,
real-entry replacement or application execution. [Every original](functions.csv),
[counts](counts.csv), [selected roots](selected.csv).

The old count286/150 leaves155 compiled originals unexamined. Their first
stops comprise35 opaque reference-extent interfaces, eight callback-prototype
interfaces,77 absent native bindings,15 component ABI mismatches and20
argument setup failures. A scheduling change in checking order cannot fix
these interfaces. This prototype selects all20 argument cases, not another
whole scheduler compilation. [Exact old stops](entry-stops.csv).

Twelve roots have one untagged complete record-pointer formal. The generic
C++ transformation validates its full physical record against the actual
image BTF, retains existing descriptions and sets checked `arg:trusted` and
`arg:nullable` parameter annotations. It leaves existing tagged arguments
unchanged. Four formals are tasks, seven runqueues and one a CPU-idle state.
Every caller must supply a real typed live object or NULL. Nominal layout
selects the requirement; it supplies no incoming capability. No source
instruction, nonnull optimization promise, field permission or global
allocation changes. There is no saved state, loop cut or re-entry. Control
continues at the original callee entry and original guarded source uses.
[Exact arguments](contracts.csv), [C++ pass](shape.cpp).

The actual callers explain the result. For `task_woken_rt`, both old and
new successful-interface callers obtain the task with stock helper158 and
the runqueue with helper154 on real `runqueues`. For `sched_idle_set_state`,
they pass `&acpi_idle_driver+24`, the actual first state inside its permanent
allocation. The **old callers already supplied these objects**; their
untagged fixed-memory callee formals rejected the attempted erasure of typed
write authority. Adding the checked object requirement aligns caller and
callee. No new native entry, private replacement global or guessed pointer
is introduced. [All100 actual callers](caller-inputs.csv).

The current driver comes from commit
`f5a9a0363f6b4f4efc2f98e3318aa18329f49e24`, with `--published-contracts`.
On the old untagged formals it uses private byte storage, rather than
predicting a future nominal interface. Its12 bodies then start checking but
all reject; for the idle-state store, byte memory is not a BTF pointer that
can be published into the real runqueue. This driver alone supplies neither
admission. With the explicit contract both drivers give the same two
admissions. The remaining eight roots retain an existing typed demand but
have no available compatible producer in this diagnostic setup; their map
arguments still refuse before any own-body check. More NULL branches cannot
repair that origin/lifetime obligation. [Five-form summary](summary.csv).

`sched_idle_set_state` admits in both checked and proof forms. `task_woken_rt`
admits only with the retained explicit checks: the proof form reads through
a nullable runqueue and refuses `R6 invalid mem access 'trusted_ptr_or_null_'`.
Its checked body completes an independent global check, then `push_rt_task`
refuses an invalid scalar access. Its complete program is still refused.
One full program per contract form admits, not two. The two additional checked
body witnesses are therefore one shared interface gain and one check-dependent
gain. [Named checker output](named-checks.csv), [loads](loads.csv).

## Comparison controls and cost

Both routes use the same source inputs, frozen compiler and native definition.
The66 real units are rebuilt with the earlier eight-rule bounds composition
and memory-use checks for checked mode. Proof mode replays the exact frozen
pipeline while omitting its NULL/backedge passes, without prototype bounds
rules. Real compiled providers remain in every linked program. The old20
control statuses all reproduce; all100 preparations succeed. Pre-load source
field declarations, including the ten previously derived per-CPU rows, are
identical in every form. No new write permission is installed.

Read back actual binary BTF for100 callers and205 argument descriptions.
Old/current drivers emit identical root contracts. The interface pass changes
exactly12 argument records. Both interfaces for `task_woken_rt` match between
proof and checked forms. One other proof formal differs:
`switched_to_fair`'s task argument becomes trusted/nullable where checked
mode retains the earlier untrusted annotation. The same generic rule runs
after different NULL-pass inference; neither form admits. Keep this output
difference visible rather than calling every interface identical.
[Binary contracts](binary-contracts.csv), [differences](contract-differences.csv).

All20 roots' ELF instruction bytes are identical across old/current drivers
and old/new explicit interfaces. The checked boundary requirement itself
adds **zero BPF instructions**, with no per-call lookup or type dispatcher.
The ordinary verifier checks the argument type at load. This is not a
zero-nanosecond measurement: neither a new JIT comparison nor full-body timing
was run. Source `sched_idle_set_state` is10 checked/7 proof ELF slots;
`task_woken_rt` is35/20. Those differences include existing inserted NULL
branches and their unchanged failure paths; size is not a latency estimate.
The void interfaces retain their diagnostic terminal failure, not an invented
Linux error return or cleanup policy. [Code](code.csv), [actual slots](instructions.csv).

Two controls replace argument0 of those same checked interfaces with an
initialized private allocation of the same size and nominal BTF record.
Both refuse `R1 type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_` at the
call, before checking any body. A correct layout does not create kernel-object
origin or lifetime, and no annotation casts those bytes into such an object.
[Negative controls](negative.csv), [C++ construction](map-control.cpp).

Previously measured same-image guard prices remain separate: NULL0.3125ns,
array selection0.625–1.875ns, per-CPU selection0.234375–1.171875ns and a real
record-word fragment−0.303..+0.625ns with comparable identical-code variation.
The latest budget fixture costs0..0.625ns at zero/one iteration and
32.027..47.852ns at64; identical-code control differences reach7.457ns at64.
These are window averages, not individual-call tails or additive prices for
all288 bodies. No full-body cost is assigned to the two newly admitted roots.
[Cost scopes](cost-scope.csv).

## Limits and handoff

The checker/JIT/image and every limit remain unchanged. Use LLVM18.1.3/BPFv4,
WK062409Z/compiler `fab7fa73a013e09e6e5a2b7946fb80e998873686`, image SHA256
`4523b5a21be188f8e51102bd6ed6881672ccde8c428040a72018b97042efd21a` and image
BTF `30e391a06231dfe5bf6ee46aaaea9f0346027cc45f8e614d5f73120bdc3442bb`.
The retained image has the approved generic typed-store/argument rules and
historical2048-function cap; tested objects contain at most29 functions,
below upstream256. All102 loader attempts finish without truncated logs;
the100 main attempts' maximum final instruction-stat record is96 at the
unchanged1,000,000 limit. The first host build omitted the instruction-iterator
header; it stops before execution and is retained under `attempts/`.

U/V: retain the actual nominal object requirement on emitted writer formals,
including nullable input where source behavior permits it; require concrete
checked producers at callers. Do not fix a private-object rejection by
attaching a record name. P: no new native producer or checker extension is
justified here; remaining pointer trust, callback type and imported-function
contracts stay separate. WK gets two new frozen checked witnesses and one
proof witness, not two gains for its newer306-admission cohort. The143
unexamined and49 uncompiled originals still prevent a complete827-body answer.
Nothing enters product code. Canonical IR/BTF/images and borrowed build trees
remain in place; all new artifacts belong only to this prototype.


After analysis and CSV push `0412273e9`, the completed raw tree was retired
(3,984 files; 545,914,880 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).
