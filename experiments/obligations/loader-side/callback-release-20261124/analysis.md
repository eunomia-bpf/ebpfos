# Stored callbacks and component code retirement

The frozen release path has explicit program, map, view and journal leases,
but a raw callback address written into a kernel object takes **no** program
reference. Ordinary RCU and Tasks RCU grace periods do not revoke that address
or wait for a callback that the object can queue later. This is the concrete
retirement gap exposed by Native2472. Its final rollback/drain guarantee is
contradicted by the workqueue dispatch into int3-filled text; successful
2494/2498 observations do not repair that gap.

This report is host-only, from Git and frozen c6426300d83284b1a41d6fc039ca20944912e017
sources. No image, kernel, loader, application or component was compiled;
CC/LD/AR0/0/0. No retirement behavior, publication policy or pipeline changed.

## Inputs and the missing final IR

The actual Native producer2470 package used by2472 was retained2474 and
transported2475. Its three runtime-inputs.tar.gz parts under
`experiments/final-real-applications/ext4-runtime-20261123/native-runtime-inputs-2470/`
contain2442 archive members, including all842 runtime objects, entry and
operations maps, BTF and original package metadata. They contain **zero**
`.bc`, `.bc.zst` or `.ll` members. The archive's README explicitly says final
IR stays on phobos-vt. The692 distinct `entries.json.load_ir` inputs are all
absent from this Git transport; missing-ir.csv lists every exact path and
all842 associated targets. In particular the missing input is
`/workspaces/store/trees/edit-loop-native/raw/ext4-native-runtime-inputs-2470/ir/647.bc.zst`.
Phobos is offline, so a full retained-IR callback/alias census cannot be
claimed or completed from these inputs.

The2472 failure directory does preserve callback-ir.json, which records the
real llvm-dis result and this store inside ext4_alloc_inode:

```
store ptr @ext4_end_io_rsv_work, ptr %36, align 8, !dbg !132652
```

The cross-check below uses existing **runtime ELF/BTF and producer records**,
not a reconstructed or recompiled substitute source tree. It provides the
available stored-address list now, with the full-IR portion explicitly open.

## Exactly what the frozen release owns

Source references in this section are to c6426300d8, not to an unrecorded
kernel rebuild. Read `kernel/ebpfos/function_entries.c` together with
`function_lifetime.h`, `operations.c`, `views.c`, and `kernel/bpf/syscall.c`.

| Explicit owner | Reference actually held and when it can disappear |
|---|---|
|Program FD/pin and other BPF owners|Ordinary bpf_prog references; closing the last owner can reach bpf_prog_put. An ELF symbol or integer address is not such an owner.|
|Entry journal prepared by entry_prepare|bpf_prog_get for the supplied entry and an extra bpf_prog_inc for its second slot; programs[count*2] retains those graphs. The journal also retains source BTF/module and native slot information.|
|Code journal from bpf_entry_code_get|bpf_prog_inc for every code_programs entry. Retaining a parent program retains its private subprogram graph, including the constructor's private callback.|
|Operations map|ops->programs references plus ops->code from bpf_entry_code_get. bpf_entry_code_retain links older code generations into the new code journal. These leases last with the map/journal, not with every object initialized by a method.|
|View/rule/decision owners|Views acquire a code journal; their actual reference owners can postpone its release. views.c releases it via bpf_entry_code_put when the view is freed. A raw work.func is not automatically a rule decision or view owner.|
|Stored raw function pointer|No bpf_prog_inc, module_get, journal owner or captured-decision acquisition occurs when INIT_WORK, timer setup, call_rcu or a field assignment stores the pointer. An API/object may have an independent explicit lifetime contract; the pointer store itself supplies none.|

`entry_link_release` first attempts detach, marks the set closing, cancels
its pending retire_work and schedules release_work. `bpf_entry_code_put`
likewise marks a code-only set closing/published, links it into entry_retained
and schedules release_work. The list membership is bookkeeping, not a new
lease acquired by every escaped address.

`entry_release_work` holds entry_lock and calls entry_switch(active,0).
On success it calls entry_source_release and entry_all_quiescent, removes
retained/sharing list membership, unlocks and calls entry_free. On a switch
error it keeps the journal and retries after HZ/10; it does not free a failed
restoration. entry_source_release drops retained source-module references
after ebpfos_code_quiescent, separately from the code graphs' references.

entry_all_quiescent visits each unretired slot and retained generation.
entry_quiescent calls ebpfos_code_quiescent if any included program is not a
permanent Core Native program, or has an associated module; otherwise it
uses synchronize_rcu_tasks alone. The executable case's implementation is
exactly synchronize_rcu followed by synchronize_rcu_tasks. It does **not**
scan heap objects, count queued work, cancel timers, wait a callback barrier,
or establish that no future call can use a saved pointer. Inactive generation
retire_work uses the same quiescence and drops its references too.
Tasks RCU's quiescent states include voluntary context switches; it is not
an enumeration proving that every sleeping/suspended old component frame
has returned. That separate frame-drain premise also needs its own evidence.

entry_free recursively frees generations and puts migration/reverse,
source-module/BTF, both entry slots, code_programs and operations-set owners.
operations_release separately puts its current program array and calls
bpf_entry_code_put for its code journal. Once the last program reference is
gone, syscall.c __bpf_prog_put removes the program ID and uses its ordinary
RCU/Tasks-Trace-RCU deferred free path before bpf_prog_free. Additional grace
periods still do not discover raw pointers in long-lived objects.
On x86, core.c bpf_prog_pack_free calls bpf_arch_text_invalidate, whose JIT
implementation fills released text with0xcc. This explains the observed
bytes; a grace period is not a persistent-address lease.

## Stored-address cross-check of all842 runtime objects

Host1249/trial1795492249486453946 on6043210e29 reuses the existing ELF,
BTF line-info and BPF instruction readers, with eight parallel processes.
All842 objects parse without errors; no object is loaded or rewritten.
The command is retained in host-request.json, the successful receipt in
host-receipt.json, and the worker output/limits in build-evidence.json.
The preliminary unannotated1248 survey is also retained in raw results.

| Retained evidence | Rows |
|---|---:|
|Unique address-materialization/sink records|204|
|Direct stores to non-stack memory|53|
|Candidate call-argument uses|108|
|Stack stores, kept separate|30|
|Materializations unresolved at a control-flow boundary/overwrite|13|
|Reviewed stored-address sites, including producer table bindings|284|
|Distinct function names in those284 rows|187|
|Producer operations-table fields / tables|186 /36|

`stored-callback-sites.csv` lists target function, storing function, object
field, class, source line, instruction and every containing runtime object.
Its284 rows comprise53 direct stores,45 reviewed handoff-contract sites and
186 producer table fields. They are static site records with duplicates
across instruction/source instances retained, not284 live objects or284
observed callbacks. The187 names include two opaque holder-identity uses,
explicitly separated from executable callbacks. Its fields were reviewed
against the frozen source and the actual BTF source annotations in
field-review.json; a nonempty field name is not an authority or drain proof.

`address-sites.csv` retains all204 records, including synchronous comparator/
wait predicates, stack spills, unused register arguments and unresolved
control-flow uses. The survey follows explicit relocation values and moves
only within a basic block. It does not infer every indirect/copied/merged
pointer, downstream callback store, dynamic instance, registration or
producer alias. Candidate call arguments alone are not proof that the callee
stores them. Only the separately reviewed Linux storing interfaces enter
the stored-site table. Full source escape/alias closure remains open with
the692 missing IRs. No source regex is used to infer a permission or refusal.

The186 operations rows come from the actual archive's operations.tsv:
`table.field -> callback`, with the original object identified. These are
the producer's prepared method bindings, not a scan of missing IR global
initializers or evidence that every method was invoked. The runtime's
bpf_operations_update stores corresponding resolved addresses in its owned
table and takes explicit graph leases. Objects which subsequently copy
those addresses require their own lifetime reasoning.

## Concrete2472 failure chain

1. Published ext4_sops.alloc_inode can run the candidate constructor. In
   actual object792, component/ext4_alloc_inode instruction39 materializes
   ext4_end_io_rsv_work, then instruction41 stores it at r6+976. Its BTF
   source line is super.c:1430, INIT_WORK(&ei->i_rsv_conversion_work,
   ext4_end_io_rsv_work). The saved field is
   ext4_inode_info.i_rsv_conversion_work.func. This agrees with the retained
   IR excerpt. The callback is a private subprogram, not a separate
   publication root whose entry restoration would redirect this raw address.
2. The inode survives the constructor and later operations. page-io.c
   ext4_add_complete_io queues that embedded work on sbi->rsv_conversion_wq
   when the conversion list needs processing. Workqueue process_one_work
   copies work->func into worker->current_func and invokes it. None of these
   raw-pointer operations increments the constructor's bpf_prog reference.
3. Rollback can restore published entries/tables while that inode and its
   callback slot remain alive. Final FD/map/view release can reach the code
   journal paths above. RCU and Tasks RCU can finish while work is not yet
   running, or before a still-live inode queues it again. Final program puts
   can therefore invalidate the private callback text without revoking it.
4.2472 serial records rollback capture334 reads/104 errors, then CPU0
   kworker/u17:1/PID18587, Workqueue ext4-rsv-conversion, callback address
   ffffffffa056a000, RIP ffffffffa056a001 and all surrounding bytes cc.
   The worker's future invocation has outlived its usable code. Final
   transaction, guest archive and final integrity records are unavailable
   after the panic; eleven completed timing segments are not clean rollback.

The source establishes the missing persistent callback lease; the observed
dispatch into invalidated text is the concrete failure. The exact **last**
journal/map/view/program put in2472 is not captured. Do not name a particular
free event or same-boot program ID without that record.2494 corroborates the
callback ownership: program158/ext4_alloc_inode, BTF134/type16677, private
ext4_end_io_rsv_work at the same numerical address, still resident at its
rollback observation. That is a different boot, not a historical address
join. Its five release probes all failed to register, so it has no last-put
trace. The coordinator reports2498 passed too; this checkout contains its
configured mounted-trace diagnostic but no full exported2498 result/trace.
Neither non-reproduction establishes that every inode callback was retired.

## Retirement requirements with the image frozen

`retirement-classes.csv` records the condition for each of the13 observed
classes: work, timer, RCU, I/O completion, journal, operations tables,
shrinker/proc registrations, kthreads, wait queues, delayed calls, global
handlers and opaque identity tokens. Representative package sites include
ext4_alloc_inode's conversion work; bio_post_read_processing's decrypt_work;
ext4_mb_init's discard work; ext4_fill_super's error timer and update work;
ext4_kvfree_array_rcu/ext4_mb_* call_rcu sites; bio.bi_end_io;
buffer_head.b_end_io; journal commit/fast-commit/inode callbacks; and the
36 prepared operations tables. Dependency-graph helper sites are included
even where this workload supplies no execution observation.

The order is to keep the old graph's **existing explicit owner references**,
stop new acquisition/submission/rearming from all old-version objects,
remove the relevant registrations or destroy their owners using existing
subsystem teardown, drain/cancel their pending and running callbacks and
descendants, and only then drop the final graph references. Detaching the
entry rule/table can happen earlier if references remain; freeing the old
code cannot. Retaining a detached link alone must not be assumed to retain
an independently closed operations map or every private graph: retain the
actual program/map/version owners for every stored address.

For the2472 inode, one flush_workqueue is insufficient while old initialized
inodes can enqueue more work. Existing ext4 unmount/owner teardown destroys
rsv_conversion_wq, flushes s_sb_upd_work, shuts down the error timer and
tears down the journal with its normal ordering. It must run while all
needed old callback graphs remain resident, and no surviving inode may
later invoke the old slot. If the workload keeps those inodes/mounts alive
and provides no complete slot-retirement boundary, the correct freeze-time
condition is to retain those code references for that object lifetime,
potentially until guest shutdown. A guessed delay or successful pair is
not a replacement for this condition. At the03:40 report stage no extra
reference/pin, unload delay, callback substitution, heap scan or runtime
instrumentation was implemented, and existing measurements are not
reinterpreted as if one were present. The04:05 approved holder preparation
is recorded below.

For RCU, stop further enqueueing and use the corresponding callback barrier;
synchronize_rcu alone does not promise all call_rcu callbacks have executed.
For timers, exclude rearming and wait synchronous shutdown/cancellation.
For I/O, drain submissions, completions and follow-on work while reusable
callback slots still own valid code. Unregistering tables/proc/shrinkers or
joining kthreads must include their subsystem's active readers and copied
pointers. These are required lifetime premises, not a request to rebuild
or add a new call-path check under the freeze.

Item14 retirement/drain therefore has an observed counterexample in2472;
claim_1 well-formed bindings and claim_4 retained runnable providers require
the escaped-callback references which these grace periods do not supply.
This is a missing model premise at the loader boundary, not a refutation
of a theorem assuming that premise. The full retained-IR site census and
the same-boot last-release trace remain named missing evidence.

## 04:05 decision: experiment-side version references

The coordinator selected existing program references as the fix under the
freeze. The segment controller now has an explicit optional
--retain-stored-addresses mode: acquire all programs owned by this version's
loader, fork an independent FD holder before bootstrap detach, verify FD
identity and preserve that child through controller/image-link exit and
rollback. It retains no attached link or policy. The parent's cleanup still
runs. There is no time-based release; surviving inode/socket slots keep the
version alive until their real teardown or the VM stops. This changes
experiment orchestration only, not the frozen release code.

With full IR unavailable the preparation retains the whole loaded version,
not a guessed minimal callback set. Historical2494 maps842 actual program
IDs to all284 known stored-address records with no unmapped containing
object. holder/retained-programs.csv lists every program and its reported
memory. JIT bytes sum24,425,202B and program memlock bytes14,872,576B; these
are separate observed fields, not an exact physical retained-memory
increment. The new holder also records RSS; map/BTF and allocator/shared
overhead need actual new guest observations.

The standalone retirement row now lists each stored-address site's graphs
and whether live version-matching program FDs cover them. It requires FD
identity and acquisition-before-retirement evidence, and writes
escaped-addresses.csv. Missing IR keeps the complete census open. Holding
a reachable provider postpones physical retirement; it does not discharge
a request to free that provider. No pipeline imports this report.

Host1253/trial1795493963254779084 on da6b68c51e passes142 controls, including
live/wrong/dead/late/version-mismatched FD evidence, incomplete census,
unmapped copies, physical-retirement distinction and program-ID memory
deduplication. Host1252/trial1795493962527407226 prepares the842-program
historical plan with committed inputs. Full Native command dry-run and
generated shell syntax pass with no guest/build. CC/LD/AR0/0/0. Preliminary
1251 used the same derived inventory before its data commit;1252 repeats it
from the committed input and supplies the published plan. Raw attempts stay.

The full-IR census and actual held-reference regression runs await phobos.
holder/handoff.md gives the unchanged Native command plus the holder flag,
the surviving-inode post-final-rollback witness, planned100 qualifying
executions over at least10 boots, zero dispatches into invalidated text,
trace-loss/liveness evidence and per-version memory reporting. These are
test targets; no repaired guest execution or safe drain is claimed yet.


## 2026-11-27 live release repair preparation

The corrected entry_release_work restores publication and removes the sharing
registration while retaining the journal and its program/map references.
entry_retire_work also retains inactive generations. Both definitions are
one proposed trusted repair package through the existing source producer
(component/prepare.py, function_entries.c recipe), installed globally before
the regression and retained until guest shutdown. This supplies a concrete
lifetime boundary for surviving callback owners without a guessed timeout,
a heap scan, a runtime check or a verifier/site publication gate. Memory
retention is deliberate and must be reported beside the regression; this is
not early reclamation or a proof that callback slots have been retired.
Preparation only: no release repair has yet been published or regression run.


Producer2136 completed0 with entry_retire_work and entry_release_work as
trusted repair roots. Retained regression CLI dry0 and global-holder shell
syntax passed. release-bootstrap-plan.json uses the existing will-preparation
service/userland disks from will-20261124/run-plan.json; the older mounted
configuration's phobos input paths are absent here. The eleven segments,
ten transitions, 2GiB/fourCPU and application commands remain the retained
ones. The existing callback witness runs after candidate-loader exit; no
userspace candidate program-FD holder is added, so the corrected kernel
journal supplies the lifetime. The repair publisher itself remains installed
until the guest stops. Normal/site2140 is separate from publication.

The selected2141 never started: its receipt is DependencyFailed after2138.
No release regression was consumed. Diagnostic2140's outer command returned0,
but its nested guest returned1 with only15 serial lines and no normal verdict;
there are zero BUG/Oops events. This is incomplete guest evidence, not a code
refusal or successful admission. The existing standalone site review reports
that missing evidence. The unstarted callback regression is queued again
behind the changed scoped run2146, using the same2136 trusted release component,
original eleven segments/ten transitions and the retained post-loader witness.
No userspace candidate FD holder or new diagnostic run is added.

Standalone review2150 completed0 with four open rows, each pending4 and zero
covered; no normal verdict was recovered or inferred. Its full report and
receipt are retained beside the2147/2148 diagnostics. The queued callback
regression is2149/trial1795835961839520069, after2146; actual publication,
post-loader callback execution and retained-memory observations remain pending.

2146 also failed in the allocator;2149 stayed unstarted/DependencyFailed.
2151/trial1795836213170806412 runs the unconsumed release regression directly,
after the scoped attempt ended. Its component, eleven segments/ten switches,
post-loader witness, placement and workload are unchanged. Queue state is
read through the configured live Pueue client: its durable state file lagged
the actual2149 DependencyFailed transition during this turn. No regression
was restarted or duplicated. Case3 remains unresolved and the agent loop
remains paused while the independent release result is pending.

Configuration provenance: `configuration.json.gz` preserves 1 original submitted command and resource snapshots from this directory. Each entry identifies its original request and retained raw-store location. These are request configurations; the receipts and analysis above provide execution outcomes. No command was rerun to package these snapshots.
