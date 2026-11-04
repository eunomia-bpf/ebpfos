# Compiler handoff to U, V, P and WK

The measured checked form admits215/827 original bodies versus118 in the paired
control:97 gains,0 losses. This is own-body admission, not215 working scheduler
replacements. WK's existing209 includes NULL/loop checks; the new array rule
adds six. All265 compiler refusals and163 bodies not reached before their own
check remain explicit. The checker image, million-instruction budget and other
limits are unchanged; each prepared object has at most48 functions.

| Change | Exact compiler form | Failure / retained state |
|---|---|---|
| NULL | Existing `ebpfos-checked-null-uses` checks an unproved pointer before address arithmetic, access or a required native argument | This image uses its existing terminal UD2 operation; no invented pointer type/lifetime. No copied argument record |
| Loop | Existing `ebpfos-checked-loop-backedges` keeps source-proved bounds and puts stock `may_goto` on other natural backedges | Existing terminal failure and known private-iterator cleanup; source SSA remains in one invocation. No continuation record or resumption |
| Fixed array | `shape.cpp` selects an actual fixed array's constant addresses with `switch(index)`. Clone exactly one original load/store per case; merge a loaded result with a PHI and continue at the original next operation | Default returns -ERANGE bits in the original integer width. No state record, new native call or copied Linux data. Existing source write metadata, width and volatility remain |

The array rule recognizes one dynamic array index, first GEP index zero,
at most64 elements and an integer result of32–64 bits. Stack arrays, atomic
accesses, multiple dynamic indices, larger arrays, callbacks and other return
interfaces are excluded. It runs after assembly requirements, before the
existing loop gate and final native reconciliation. The ordinary verifier
still checks every case, pointer, field, permission and failure path.

Six additional originals: `__accumulate_pelt_segments`,
`__update_load_avg_blocked_se`, `__update_load_avg_se`,
`__update_load_avg_cfs_rq`, `update_rt_rq_load_avg`, `update_dl_rq_load_avg`.
These use the original `runnable_avg_yN_inv` table in real Linux storage.
[Six fresh original checked controls](array-controls.csv) all reject variable
offsets under the same image/loader; their real compiled providers are linked.
Five also have inserted NULL guards. The table's numeric index can already be
bounded while a typed kernel pointer still rejects a variable offset; a range
comparison alone is insufficient. Constant addresses make the individual
accesses visible to the checker. [Every function](functions.csv).

The new rule fires on65 accesses in17 source units, producing904 constant
cases; six of those originals admit. The counts include units later refused
by another stage and are not unique operations in a linked scheduler.
[Static unit counts](guard-counts.csv). Among the97 gains, first proof-arm stops
are89 NULL, seven loop and one table offset. Do not attribute these as97
independent check effects: several functions need multiple changes.

Measured isolated call additions: NULL0.3125ns; valid four-element dispatch
0.625–0.859ns and32-element dispatch0.625–1.875ns. Per-copy spreads and p95 are
retained. The NULL worker keeps one conditional and grows26→38 JIT bytes;
array workers grow57→115/972B. This is a branch/address-selection diagnostic,
not original scheduler/native body timing. Earlier U loop diagnostics cost
13.4–24.5ns per call for16–128 iterations on another image; they are reused
without claiming a current-image loop measurement. [Prior budget data](prior-budget-cost.csv).

U can preserve known nonnull caller contracts where every call satisfies them,
and preserve concrete source loop bounds to avoid an unnecessary budget. P/U
can evaluate a bounded read-only view of the same original array bytes, using
the existing scalar-global view approach, to avoid a32-case address selection.
No new array-memory binding has been measured here. Do not remove a guard
because a fixture never takes its error exit.

The remaining checked first stops include43 scalar-only native-argument
rejections and32 typed cpumask variable offsets, followed by ownership,
pointer-store authority and pointer provenance failures. A NULL check cannot
create a referenced object or a compatible native prototype. This mode adds
no generic predicate for an arbitrary address's dynamic type or lifetime.
P's234 missing native-frame inputs belong to this frozen checkpoint and need
the actual input/ABI repair, not another guard. Newer queued compiler results
are not folded into this paired count.

Integer width alone does not reserve an error result, propagate it through
callers, release source locks or roll back partial writes. Budget exhaustion
is terminal on this image; scheduler workload non-exhaustion is unmeasured.
These forms supply admission alternatives under the requested prototype
policy, not an unconditional Linux-equivalent runtime. RT receives no new
real-entry/switch credit from these loader tests.
