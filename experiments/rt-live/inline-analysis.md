# Entry body inlining and call accounting

**17 functions execute both compiled versions at their real Linux entries,
including four scheduler functions**, up from 14 in the previous round.
23 entries verify; 22 publish and switch; five published entries are unreached.
Zero bounded BusyBox output/status differentials fail. These are isolated
replacements, one active at a time. This does not replace the scheduler as a
whole and does not meet the maintainer's direct-call or full-coverage targets.

[Per-function records](../../archive/experiments/rt-live/inline-data/functions.csv), [counts](../../archive/experiments/rt-live/inline-data/counts.csv),
[first stops](../../archive/experiments/rt-live/inline-data/first-stops.csv), [per-call comparisons](../../archive/experiments/rt-live/inline-data/costs.csv),
[call distributions](../../archive/experiments/rt-live/inline-data/calls.csv), [ownership checks](../../archive/experiments/rt-live/inline-data/protocols.csv),
[switch requests](../../archive/experiments/rt-live/inline-data/operations.csv), [guest identities](../../archive/experiments/rt-live/inline-data/guest-identity.csv)
and [counterexamples](../../archive/experiments/rt-live/inline-data/counterexamples.csv) retain the actual scope.
There are no function names or function-specific argument lists in the product
adapter, publication manager or workload controller.

The frozen input remains the union of the completed WK BusyBox and scheduler
own-body verdict tables used in the previous round: 232 names, including the
139 admitted scheduler entries. Their numeric IDs are joined to saved source
artifacts by symbol. These older table scopes overlap and include support
entries; they are not a fresh measurement of all 3,270 image admissions. Only
96 typed source units remain available, with 136 retired units reported as
missing. No whole-image batch was run. The current 139-scheduler/98-BusyBox
operator target is not claimed complete by these older denominators.

The adapter now uses ordinary LLVM inlining to put the compiled root body
inside its native-entry adapter, eliminating an otherwise unnecessary BPF call.
It preserves the original definition and transports any source-write ownership
onto copied writes. The scalar argument packet, pointer layouts, native symbol
bindings and result checks remain unchanged. 42 roots inline; ten retain their
compiled call boundary because a pointer formal or constant-offset derivative
is passed to an external pointer consumer. All 52 available emitted objects
face fresh KVM admission; 24 reject verification, four fail object opening and
one fails relocation. The remaining 44 available units still stop at binding,
ABI or storage checks.

Unconditional inlining was tested first. It newly admits lapic_next_deadline,
d_op_flags and tracefs_d_revalidate but loses swake_up_one at its native lock
call: `R1 must be referenced or trusted`. Native context pointers and compiled
global inputs have different verifier contracts. The final common rule retains
that pointer boundary, restoring swake_up_one without changing the verifier or
asserting new pointer trust. All three new admissions remain. 59 host controls
cover unchanged source bodies, both entry shapes, source-write metadata,
physical packets and native ABI execution. Host results are diagnostics;
execution credit comes from the completed KVM pair.

All 17 executing entries pass the same bounded differential: file, process,
signal and arithmetic workload output and exit status match separate native
Linux, before/after switching and after removal. 486 ownership/accounting
checks pass. Source program counts total 52,598 during counted controller
windows, including publication and background activity. tracefs_d_revalidate
can be reached by the controller's trace-file operations; this is actual entry
execution, not evidence that the BusyBox script uses tracefs. Five publications
record no source calls. _find_last_bit still refuses binding with EBUSY and
gets no execution credit; its exact attachment conflict remains unresolved.

The final version is left bound for a further workload with BPF run accounting
disabled. Closing the accounting descriptor happens outside the timed interval;
counter snapshots confirm both program counters remain frozen. Native and
compiled arms keep the same function-graph observation at the original entry.
The binding and source code do not change between the counted and uncounted
phases. Removal re-enables accounting so that retired-count checks remain
meaningful. Program-body run_time is not used as whole-call cost.

Sixteen entries have native/compiled samples in that workload window. The
per-function median differences have p10 +152.5 ns, median +250 ns, p90
+785.25 ns and range +70 to +3,331 ns. Examples, native/compiled median:
fault_in_kernel_space 100/170 ns, __accumulate_pelt_segments 395/550 ns,
vruntime_eligible 400/800 ns, pid_delete_dentry 810/1080 ns and swake_up_one
5760/6865.5 ns. The CSV gives per-function p90/p99 as well as medians.
tracefs_d_revalidate has only one sample per arm, 1950/5281 ns; the workload
does not access tracefs, so this observer-window sample is not credited as a
BusyBox-operation cost or meaningful tail distribution. lapic_next_deadline
executes both versions but has no selected-function samples in the final
window; its cost is unavailable. Other window samples may include concurrent
kernel work and controller boundaries, not exclusively BusyBox task IDs.

Both guests have four CPUs and 1 GiB, running the same retained L1 Linux 7.1.8
#6 image. Both boot logs mark TSC unstable due to inter-CPU skew and finally
select HPET. Function-graph durations retain that observer's clock behavior;
these are not isolated cycle measurements. Separate guests, ordered warmup,
scheduling and instrumentation prevent assigning the change from the previous
round's +229.5 ns aggregate to inlining or accounting alone. No speedup or zero
cost follows. The standard BPF trampoline still performs execution-context,
RCU/migration and recursion work on each invocation. Removing an adapter call
and diagnostic accounting does not make that path a plain direct call.

22 successful switch requests have median 323.394 ms, range 255.625–391.720 ms,
including request transport and existing L1 grace periods. Requests occur while
the workload child remains alive; this does not establish an in-flight source
frame at each switch. Entry publication is exclusive and resolved in the cold
path, but direct-call activation, all-CPU component publication and quiescence
without per-call BPF context work remain required. No KOperation, native
registration, kernel rule or verifier budget changes in this step.

Raw `results/rt-live-inline-20261015-01/` retains preparation, host controls,
compiler records and the owned build archive. `unconditional-inline.tar.gz`
retains the first tool and emitted inputs. The two admission runs are
`results/rt-live-entry-inline-preflight-20261015-01/` and `-02/`; the latter
restores all 20 prior admissions and adds three. The two paired runs are
`results/rt-live-entry-inline-paired-20261015-01/` and `-02/`. The final compiled
arm was interrupted during output export; its partial serial and commands are
under `-02/interrupted/` with no execution credit. Identical inputs were rerun
to completion against the already completed separate native arm.

LLVM/Clang is 18.1.3. Source units retain WK compiler
1496379919ce1b401bda0d26e243431c8db6b031, source key
`aff917c4cfbe6a4e3316ff41b42053483c68ca76c1261631cc59f40d756a1866`.
The manager uses the retained runtime compiler source key
`b2bffcd53844efed27fe59b021d1e4e48a343a46d40293f8082fa5b34a1fd6b5`.
The execution image SHA256 remains
`ce79bfa9328c654e6c419cf3bc79c91659e4e7bfae683a8b8f137cfa3f31f134`.
Current tool/controller/manager hashes are in execution-build-record.json.gz;
this step does not build the current shared kernel checkout. The archived
owned build is checked before deletion after push; canonical IR, BTF and images
are not copied.
