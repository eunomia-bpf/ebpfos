# Original exec stack bounds switched with live calls

The compiled runtime now replaces `bprm_stack_limits` alongside the previously
executed `d_op_flags` and `vm_stat_account`. Separate native/compiled four-vCPU
KVM guests match256 file cases,256 directory/symlink cases,256 real exec
results and eight32-line BusyBox outputs. Eight switches hold an old exec
call; every held call finishes in its original version. Eight wrong-target
partial updates reverse correctly, and the final compiled inverse removes all
three registrations. All61 [extracted checks](../../../archive/experiments/rt-component-runtime/native-entry/exec-data/checks.csv) pass.

The [selection](../../../archive/experiments/rt-component-runtime/native-entry/exec-data/selection.csv) comes from WK's completed scoped
`144219Z` table: IDs13311,13029,12077 all admit their own bodies and closures.
`bprm_stack_limits` is the new runtime original. It owns the lower argument
stack bound used by exec, is reached during real BusyBox execution, and has a
closed body over direct scalar fields. Its inline `bprm_set_stack_limit`
helper is already part of the original body. It needs no native import or
new KOperation. This adds one distinct executed replacement; it neither
changes WK's admission totals nor establishes80% of the BusyBox path.

Source is extracted in place from the execution image's retained original
`fs/dcache.o`, `fs/exec.o` and `mm/mmap.o`. The source group is byte-identical
across the three new runs. The fixture tool's existing C ABI normalization
retains source names and calls. The source and typed adapters are linked and
lowered together through the separately restored component compiler. Writers
remain static subprograms checked in their actual entry contexts. Version2
applies ordinary O3 to the same selected source. Each version has one ELF
object, with separate admitted entry programs and immutable direct-call graphs.
The original code is unchanged.

The new source write is eight bytes at offset16 of native BTF49961,
`linux_binprm.argmin`. The four existing mapping-accounting declarations remain
eight-byte fields at offsets296,320,328,336 of BTF50800. [Field declarations](../../../archive/experiments/rt-component-runtime/native-entry/exec-data/fields.csv)
are supplied before verification, for the source function that performs each
write. The new entry binds native BTF function38604, with its actual
`linux_binprm *` argument and integer return. Missing authority and authority
assigned only to the adapter both refuse EACCES. The19 context/field/epoch/
return controls pass. No pointer fact or verifier limit is weakened.

Raw execution is `results/rt-busybox-exec-20261014-03/`. Each native/compiled
guest uses KVM, four vCPUs and1 GiB, run separately. Source program loading,
publication, rollback and registration inverses execute in the existing
`runtime/link/compiled/load.c`, `tracing.c` and `tracing_set.c`, lowered by the
runtime compiler. Their policy and journal algorithms do not change for this
group. C++/libbpf still prepares ELF/BTF/maps and source field tables, and
supplies observations/syscall transport. Complete preparation after handoff
remains open. The compiled C and C++ snapshots byte-match the committed files;
the final runner only corrects a diagnostic caption from “filesystem entries”
to the actual selected names. Executed snapshots retain the original caption.

Eight child processes are created before threads, loading or registration.
Their known TIDs initialize immutable diagnostic configuration. Each waits on
a pipe until its trial starts, then executes BusyBox `true`. Its actual
`bprm_stack_limits` adapter records the old version, performs a bounded test
delay and calls the original body. The controller observes that exec is still
in flight before invoking the compiled set update. The existing synchronous
L1 entry update waits for old callbacks. Afterward, the old child's first/last
markers agree, its exec succeeds, and further ordinary calls leave all retired
version observations unchanged. No test delay is installed on accounting in
this mode. TIDs and task command names are observations, not authorization.

Each trial first attempts a partial update whose second program belongs to
the directory entry. The kernel returns EINVAL after the first entry updates;
compiled recovery reverses that applied prefix. All eight histories retain
the previous set epoch, IDLE state and original program descriptors. Successful
updates then advance the set epoch once. The final group inverse removes
three registrations before source descriptors close. This covers the runtime's
entry registration ledger. These bodies do not register timers or work items;
automatic collection/rebinding of general source effects is not established.

The [exec cases](../../../archive/experiments/rt-component-runtime/native-entry/exec-data/exec-cases.csv) use stack limits128 KiB,1 MiB and8 MiB
and six argument shapes: one64-byte argument; eight4096-byte arguments;
32 or128 arguments of8192 bytes; and17,000 or40,000 two-byte arguments.
An empty environment keeps the compared input fixed. A close-on-exec pipe
distinguishes successful exec from its returned errno; wait status is also
compared. Both guests produce144 successful execs and112 E2BIG returns, with
zero mismatches. Large strings can fail later during copying; many short
arguments also exceed the pointer-space limit inside the replaced function.
Both compiled versions return source E2BIG24 times and successfully update
the live argument bound:972 and916 changed-bound observations. The readback
checks `argmin <= p` on success, not a general refinement proof for every exec.

[Final counters](../../../archive/experiments/rt-component-runtime/native-entry/exec-data/counts.csv) show1,936 original stack-limit entries,
1,664 attributed to actual tasks named BusyBox. Directory flags sees3,776
BusyBox calls; accounting sees26,722 total calls,18,437 attributed to BusyBox.
Every entry/version has positive BusyBox attribution, conserved entry/exit
counts and zero bad readbacks. Accounting still checks actual `total_vm`
deltas; its other three declared field stores are not independently read back.
Task command attribution describes this workload and is not a uniform
whole-kernel census. No object is copied per ordinary call.

[Timings](../../../archive/experiments/rt-component-runtime/native-entry/exec-data/timings.csv) include deliberately held calls and existing
grace periods. They measure completion of publication, not the instant an
individual call site changes:

| Operation | Minimum | Median | Maximum |
| --- | ---: | ---: | ---: |
| Three-entry switch |870.070 ms|1,365.245 ms|1,999.005 ms|
| Refused partial update and reversal |805.769 ms|869.378 ms|1,030.799 ms|
| Native small-argument fork/exec/wait |1.072 ms|1.329 ms|8.126 ms|
| Compiled small-argument fork/exec/wait |1.218 ms|1.520 ms|10.495 ms|

The48 ordinary small-argument timing samples per guest include pipe creation,
fork, exec and wait, with source entries instrumented by test counters.
Separate mmap/touch/munmap batches have medians67.786 us native and69.670 us
compiled, with substantial spread. There is no ordinary-call journal lookup
or added runtime switching counter, but these timings do not isolate its cost
or establish zero overhead.

[Program readback](../../../archive/experiments/rt-component-runtime/native-entry/exec-data/programs.csv) shows117/175/73 instruction slots
for directory/exec/accounting in version1 and117/177/73 in version2. Exec JIT
sizes are1,187/1,197 bytes. The manager verifies at3,945 processed instructions;
exec at327/336, directory at2,218, accounting at79. Every limit stays1,000,000.
LLVM is18.1.3, with actual lowering bundles/commands and verifier output retained
compressed. The reused L1 image has source commit
`afcb9745d94aecc2c106f8908342d2ff27172d3b`, bzImage SHA256
`a97dc24dffb5fd5e71d5ea08705c36aeb427b4544efc8cda1046dc99734d15f7`, at
`.build/rt-native-entry-20261014-01/image-final`. This is the existing generic
typed replacement substrate and verifier extensions, not an unmodified stock
kernel or the newer concurrent gitlink. No kernel/compiler rule is changed.

[Run history](../../../archive/experiments/rt-component-runtime/native-entry/exec-data/attempts.csv) retains all four new raw roots. Run01
already matches all cases with a held accounting call, but does not hold exec
or exercise source pointer-space refusal. Run02 holds actual exec and adds
many-small-argument cases; its controller completes without failures. Run03
adds ordinary fork/exec/wait timing; it supplies the final61 checks above.
There are no rejected or failed KVM attempts in this step.
`results/rt-exec-setup-regression-20261014-01/` freshly repeats the preceding
two-entry setup group on the final shared harness:48 checks,256 file cases,
256 type cases and eight BusyBox outputs pass. [Source regression](../../../archive/experiments/rt-component-runtime/native-entry/exec-data/source-regression.csv)
confirms its source and both field tables match the earlier setup run04.
The extractor additionally rechecks saved119 filesystem lifecycle checks and
saved130 rseq checks; those are retained execution, not new runs here.

This is compatible code replacement per entry. The set has no atomic view
across separate entries or their enclosing native callers. All live type
layouts remain unchanged. Complete source effects, all-user/alias ownership,
wait/interrupt handover, one-epoch layout migration and rollback, complete
runtime preparation and physical code/storage reclamation remain open.
The selected source bodies have no calls into native dependencies; surrounding
execution remains within the coordinator's open-boundary stage. No whole-image
batch or new KOperation runs. Raw output is compressed; canonical IR/BTF/images
remain in place, with no raw retirement before the analysis and CSVs push.
