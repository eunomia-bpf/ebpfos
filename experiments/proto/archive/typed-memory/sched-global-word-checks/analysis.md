# Word-bound check and compiler handoff

The complete accounting is217 admitted/182 independently rejected/163 not
reached/265 not compiled, of827 scheduler originals. The two new admissions
are actual scheduler logic: `set_task_cpu` and `sched_balance_trigger`.
All215 earlier admissions survive. [Function kinds](function-kinds.csv).

The source shape is `word = cpu >> 6; p = &__cpu_online_mask[word]; load64(p)`.
The actual global contains one64-bit word. At the load, test `word != 0` and
take an explicit failure path; otherwise load constant offset0. Preserve the
separate `cpu & 63` bit selection and every original following operation.
Check at the memory operation, so a speculated GEP before an early return does
not introduce an early trap. [All43 sites](sites.csv) records source function,
original global, line and failure form. There is no saved frame or continuation.

The narrow match excludes private program globals, nonzero base offsets,
larger objects, atomics, partial-word accesses and non-memory address uses.
It adds no field authority, per-CPU selection, pointer type or lifetime fact.
Failure uses encoded -ERANGE or the image's existing terminal operation; an
integer result alone does not reserve an error value. Source cleanup, locks,
caller error propagation and real-workload non-failure remain unmeasured.

All562 prior compiled units are inspected;38 change. Their125 dependent linked
programs are rebuilt with the real compiled providers. Five have an unavailable
provider and retain that stop, with no fabricated native replacement. The120
changed complete objects get fresh normal verifier calls. Old named evidence
is discarded for every changed program, including unchanged bodies within it.
The437 complete unchanged program witnesses are reused under the identical
image, loader, field table and program contract. [Fresh loads](new-loads.csv).
New programs have at most36 functions; the historical2048 cap is not reached.

The word check advances29 tracing units to a later failure:
`percpu_ptr_or_null_` is passed where a nonnull per-CPU pointer is required.
The inspected operand is a volatile pointer read from `tracepoint_srcu`, then
passed to a lowered per-CPU RMW instruction. The frozen checked-NULL pass sees
ordinary accesses/native calls but does not guard this inline instruction's
address argument. This is the next explicit-check candidate for U. A NULL
check must keep the existing per-CPU type and source write declarations; it
cannot create either. Two other changed units still need a bounded heap view.

The cost fixture uses real `__cpu_online_mask` bytes, not a copied mask. The
proof worker declares checked `arg:max:0`; the caller checks index0 before
the timed batch. The checked worker accepts a general index and returns
-ERANGE outside the one-word object. Both valid forms return15 in this four-CPU
guest. All378 windows/48384 calls and six error controls match; three callers
passing1 to the zero-index interface are refused with `scalar exceeds declared
global maximum 0`. No guard or range annotation is applied to arbitrary Linux
interfaces from this fixture.

The paired median is+0.625ns/call, per-copy medians+0.547–0.859ns, paired
p95+0.938ns. Both workers have seven loaded BPF slots; JIT bytes grow74→78.
[Code](cost-code.csv) records branch counts and exact extents, with full loaded
BPF/JIT bytes in raw. Address folding offsets some branch work; this is not
an additive instruction-price model or an original scheduler/native timing.
No sample is removed. Actual before/after clocks are TSC.

Raw `results/proto-sched-global-word-checks-20261016-01/` retains the frozen
source-header snapshot, pass/host controls, all unit changes,120 load results,
two census KVM groups, cost guest/metadata/code and failures. It borrows
`results/proto-sched-explicit-checks-20261016-01/` units/tools in place; those
inputs remain while this run reads them. No own `.build` tree is created or
removed. U/V/P/WK receive the exact rule and remaining failures here; RT gets
zero entry or activation credit. No whole-image batch or product change.

Raw retirement (October16): this completed run's raw tree has been removed
after its analysis and CSV were pushed. Source and extracts remain; see the
[retirement record](../sched-percpu-operand-checks/retirement.md). Earlier raw-retention statements describe
the state at result publication. Rerunning the incremental commands requires
regenerating their earlier-run inputs first.
