# Generic entry framework: scheduler and BusyBox

The same framework loads, activates, switches and removes compiled Linux
functions at their own entries. **Fourteen functions execute through existing
callers, including four scheduler functions. All fourteen execute both versions;
zero final BusyBox workload differentials fail.** Twenty entries verify,
nineteen publish and switch, five published entries are unexercised, and one
verified entry refuses attachment with EBUSY. These are isolated replacements,
one resident at a time, not a simultaneously replaced scheduler. The [recorded final-guest setup](data/reported-parent.config.json) identifies the final measured cohort.

[Function records](data/functions.csv), [counts](data/counts.csv),
[first stops](data/first-stops.csv), [ownership checks](data/protocols.csv),
[cold operations](data/operations.csv), [whole-call distributions](data/calls.csv)
and [cost comparisons](data/costs.csv) are generated automatically. The previous
separately developed runtime groups are not added to this cohort's counts.
[Counterexamples](data/counterexamples.csv) retain an actual ABI error repaired
before this publication; the earlier affected execution receives no credit.

WK's completed `wk-busybox-open-scope-20261015T035022Z` and
`wk-scheduler-cut-20261015T052501Z/sched` own-body tables select 232 functions.
Their union contains 142 scheduler names and 100 canonical BusyBox names;
these scopes overlap. The scheduler table contributes 139 admissions, and
three more scheduler names are admitted in the BusyBox table. These are
own-body admissions at the open native boundary, not closure proofs.

Only 96 selected compiled source members were retained. WK retired the other
136 typed intermediates; all 139 typed unit blobs referenced by its scheduler
compilation records are gone. Eleven scheduler bodies remain available through
BusyBox artifacts. Missing IR is reported separately from verifier rejection.
The final common adapter emits 52 members and refuses 44 at instruction binding,
ABI or storage checks. Of those 52, twenty pass fresh entry verification,
27 fail verification, four fail ELF opening and one fails native relocation.
No whole-image compilation or load batch was run.

The executing entries are fault_in_kernel_space,
copy_from_kernel_nofault_allowed, pid_child_should_wake, sigaction_compat_abi,
__x64_sys_rseq, vruntime_eligible, arch_cpu_idle_exit,
__accumulate_pelt_segments, swake_up_one, rcu_gp_slow, is_mergeable_anon_vma,
__zone_watermark_ok, inode_just_drop and pid_delete_dentry. Their program
statistics total 51,941 calls in the final controller windows, including cold
publication work and background kernel callers, not exclusively BusyBox calls.
The configured kernel has no-op implementations for some entries, including
sigaction_compat_abi; reaching one establishes no behavior absent from this
configuration. Five other entries publish without observed source calls.
_find_last_bit verifies both versions but refuses binding with EBUSY, including
when the controller enables function-graph observation only after publication.
Its candidates are released and the native entry remains active. The precise
attachment conflict is not established; there is no replacement credit.

Each controller runs the same deterministic BusyBox file, process, signal and
arithmetic workload. It publishes version1, requests version2 while the workload
child is alive, completes a wholly version2 workload, removes the registration,
then runs again with the original native entry restored. All three outputs and
workload statuses match a separately booted native guest. All 287 recorded
compiled ownership checks pass, including the refused attachment's handoff and
stale-cleanup controls. Successful publications also reject active close and
stale updates/removal, complete current removal, stop retired program counts
and close both descriptors. Unreached entries get no source-differential pass.
This is a bounded OS-observable differential, not a proof for every argument
or internal side effect.

Nineteen update requests complete: median 370.966 ms, range 275.691–375.888 ms,
including request transport and L1 grace periods. The existing L1 mechanism
waits for old callbacks before releasing their program. This run introduces
no per-source hold to establish that each individual update caught a source
frame in flight. Earlier held-entry experiments remain separate evidence for
that drain mechanism. Saved-frame/context replacement, all-user exclusion and
joint graph publication are not established here.

Function-graph observation measures whole calls at their original entries.
Both arms use the same observation; only the wholly version2 phase supplies
ordinary-call comparisons. Across fourteen per-function median differences,
p10 is −0.5 ns, median +229.5 ns and p90 +789.3 ns; the range is −51 to +1479 ns.
Native/compiled medians include fault_in_kernel_space 100/180 ns,
__accumulate_pelt_segments 461/550 ns, pid_delete_dentry 930/1200 ns and
swake_up_one 8832/10311 ns. These are separate-run distributions with scheduling,
tracing and BPF run-statistics costs; negative differences establish no speedup.
There is no zero-overhead result. The generated source call path reads no
publication journal and performs no symbol lookup or diagnostic hold.
Program-body run_time remains raw and is not substituted for whole-call cost.

Final review found an actual ABI counterexample. The first adapter checked the
logical source prototype and LLVM register kinds, then passed a native object
pointer to a lowered argument-packet parameter. Both use LLVM ptr, but the
callee first loads an argument word from the packet. The bounded BusyBox stdout
comparison missed this error. pid_delete_dentry's second-phase graph counts
were 225 native versus 450 compiled. A synthetic native ABI execution reproduces
the old adapter's SIGSEGV, independently of the output comparison.

The common adapter now decodes the compiler's existing scalar-tail description,
maps registers and packet fields to original native argument positions, and
constructs caller-owned packet storage. Native pointer stores stay typed;
there is no pointer-to-scalar permission or verifier change. Actual physical
pointer layouts are checked separately from the retained logical signature.
Both the pointer-packet and reordered register/packet native ABI differentials
pass. Source bodies remain unchanged. Fresh KVM admits twenty entries after
this repair; pid_delete_dentry now records 225 calls in both native and compiled
second phases. Its corrected body executes both versions. All 41 host ABI,
layout, constant-storage and instruction-binding controls pass.

Other observed setup failures and repairs are retained. Unused initializer
witnesses pulled in unrelated native callbacks; after binding actual storage,
normal data DCE removes only non-emitted/dead graphs. A generated context
argument lacked a BTF name; it is now named. Live named storage cannot use the
anonymous-literal constant exception. Combining verdict tables by numeric row
ID selected unrelated units and missed five source names; a machine-generated
artifact manifest now joins by symbol. A JSON report borrowed names from erased
globals; the common importer now owns those strings (U commit02b249cd5).

Earlier trace collection did not truncate its controls, accumulating filters
and samples. O_TRUNC repairs the observation. A later pair's 26 false cleanup
assertions expected EBADF from BPF_OBJ_GET_INFO_BY_FD; this kernel returns EBADFD
for a missing descriptor. The final check retains that result and independently
checks fcntl returns EBADF. Publication now precedes optional tracing, so
observation setup cannot itself prevent activation. This does not resolve the
remaining _find_last_bit refusal.

Some frozen source members contain already-lowered instruction descriptors
whose numeric BTF IDs belong to another image. Actual raw rejections include
IDs that resolve to a non-function or an unregistered instruction descriptor.
Before publication, the adapter now checks each emitted descriptor use against
its compiler-recorded symbol and the execution image. Mismatches refuse rather
than accidentally calling another primitive with the same numeric ID. This
moves 25 first stops to native_instruction_binding, including later ABI/storage
stops; it is not 25 repaired compilations. Twenty entry-admitted objects are
unchanged. All 260 final emitted IR/object/field artifacts are byte-identical
before/after this check; no new guest rerun is needed for unchanged programs.
Re-emission against the matching image remains required for those instruction
bindings. There is no new KOperation, registration, verifier rule or budget.

Both arms use real KVM, four virtual CPUs and 1 GiB, with retained RT Linux
7.1.8 #6 image SHA256
`ce79bfa9328c654e6c419cf3bc79c91659e4e7bfae683a8b8f137cfa3f31f134`.
It has the existing L1 replacement mechanism and TRACING native-call binding.
The manager is C compiled through source key
`b2bffcd53844efed27fe59b021d1e4e48a343a46d40293f8082fa5b34a1fd6b5`, revision
88fc8c514, LLVM18.1.3; it verifies at 1155 processed instructions with unchanged
1,000,000 limit. Source units come from WK compiler1496379919, source key
`aff917c4cfbe6a4e3316ff41b42053483c68ca76c1261631cc59f40d756a1866`.
They receive fresh entry checks here; no admission is inherited across images.
Frozen C++ headers, selected IR, runtime compiler record, binaries and build
commands are retained. Canonical IR, BTF and images were not copied.

Raw roots are `results/rt-live-20261015-01/` (preparation, identities, selected
source artifacts, host tests, old/new compiler products and retained build),
`results/rt-live-entry-preflight-20261015-01/` through `-04/` (load attempts),
and `results/rt-live-entry-paired-20261015-01/` through `-05/` (separate native
and compiled KVM arms). Final entry verdicts come from preflight04 and execution
from paired05. The pre-packet build, failed host ABI differential and paired03
remain as the counterexample. Every raw guest report and serial transcript is
compressed; small committed CSVs stay below 1 MB each.

The full admitted-set objective remains open: recover selected typed IR, bind
instruction IDs and per-CPU storage to the matching execution image, preserve
remaining original/physical ABI projections, and transport source object/field
contracts through entry adapters. Current first stops and every unavailable
member are explicit. One-at-a-time code updates do not establish joint component
linking, complete source-effect ledgers, all-user layout migration/rollback or
physical storage retirement. Work can continue without operator intervention.
