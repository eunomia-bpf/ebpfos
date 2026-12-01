# A numeric descriptor can name a different object after syscall restart

A runtime cannot pin a syscall's original object across a user signal handler and assume Linux would use it again. Automatic restart performs another descriptor lookup, so a handler's replacement can change selected data, EOF and wait queues.

## What happened

On 2026-10-10 [dfc905e2](https://github.com/eunomia-bpf/ebpfos/commit/dfc905e2) published this bounded native experiment. GCC/G++ 13.3.0 and QEMU 8.2.2 ran four-vCPU/512-MB KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63. No compiled eBPF or stock admission was tested; this lesson reviews the published evidence.

[This native KVM prototype](../../experiments/proto/archive/process-versions/pipe-restart-fd-rebind/README.md)
held a read on an inherited ring or linear pipe-like object. The signal handler
used `SA_RESTART` and either left its reader fd alone or replaced it with the
opposite-layout reader using `dup2`. All 24 cases passed. In all 12 replacements,
the original object's interrupted attempt unwound, and the automatically
restarted read entered the replacement object's operations/wait queue. Controls
re-entered the old object. The syscall's numeric fd remained 4 in both policies.

The unselected object's distinct bytes and writer close did not complete the
reader during separate 30 ms observations. Selected data and writer close
returned matching bytes/EOF; every unselected payload remained intact for its
later drain. Handler dup2 took 1.430–2.740 us. All 48 objects were freed with no
wrong-layout accesses, and native module unload succeeded.

All 48 matching transfers compare 1,536 bytes, including unselected payloads' later drains. All 24 old waits return internal ERESTARTSYS; unchanged controls reinstall an old-object waiter, replacements install a new-object waiter. The analysis retains 96 read entries, 24 interruptions, 72 successful reads and 48 writes. Module-wide `run_*` counters repeat across CSV rows and are not summed. Timing includes clock/syscall/handler work and scheduling; it establishes no switching latency.

## Root cause

Linux retries the syscall instruction for this signal action, and `ksys_read`
looks up the numeric fd on each new entry. The handler changes the fd-table
slot before that lookup. A runtime which pins the original object across the
user handler and automatic retry would change Linux's data and EOF behavior.
Preserve the source's lookup boundary. This differs from an individual entered
kernel attempt, which uses its already-selected file/operations until it exits.

The parent retained reader references for inspection and draining; no object or
code was reclaimed during the handler. This bounded native device is not a
kernel-view runtime, actual code replacement, a full restart/pipe contract or
compiled eBPF test. The TSC diagnostic and summary split two console rows;
extraction joins only their recorded fragments and preserves compressed raw.

[Analysis, timing limitations and raw path](../../experiments/proto/archive/process-versions/pipe-restart-fd-rebind/analysis.md)
and [24-row CSV](../../experiments/proto/archive/process-versions/pipe-restart-fd-rebind/measurements.csv)
provide the evidence, with raw `results/px1-pipe-restart-fd-rebind-20261010a/`. Original raw and outliers remain; split console rows are joined only from their recorded fragments.

## Options and trade-offs

Pinning the initial object across the signal handler simplifies runtime version ownership but changes the observed Linux lookup contract. Repeating the numeric lookup at the real restart boundary preserves it with ordinary source lookup/reference work. Redirecting an already-entered attempt would instead change its wait/lifetime semantics. Migrating layouts needs additional proof and runtime effort; this control retains both objects and measures no migration. The faithful boundary fits [Design P4/P5/P10](../../docs/design.md), while stock verification of the compiled runtime remains separate. No general performance benefit follows from bounded dup2 timings.

## Decision and rule location

[Design Safety and Per-process kernels](../../docs/design.md) own source-faithful restart and object binding. The prototype read method owns its ERESTARTSYS return and waiter cleanup; native Linux owns automatic retry and the fresh `ksys_read` lookup. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns evidence scope. No product coexistence rule is added.

## Notice it early

Use different layouts and distinct queued bytes, inspect both wait queues, and replace the fd in a real user handler. Compare automatic restart with an entered operation that never exits. An unchanged numeric fd or later ioctl does not identify the earlier attempt's binding.

## Related lessons

[Interrupted pipe restart](px1-pipe-signal-restart.md), [in-flight descriptor replacement](px1-pipe-inflight-fd-rebind.md), [sleeping object views](px1-sleeping-pipe-views.md), [partial restart effects](px1-entry-restart-partial-effects.md).

## Competing view writers need one update owner, 2026-10-16

The [PP threaded update run](../archive/experiments/pp-process-versions/updates-analysis.md)
repeats the numeric-descriptor distinction at process-view publication.
Writer0 selects one view, writer1 selects and rebinds another, then writer0
rebinds: its callback snapshots writer1's view. Native and compiled KVM each
reproduce32 wrong requested-policy results at
`results/pp-updates-20261016-02/`. The earlier same-CPU-per-group diagnostic is
retained at `results/pp-updates-20261016-01/`.

RT's C update client now serializes cooperating writers across selector
replacement and the object's own all-or-old rebinding callback. All96 real
split decisions pass per guest; separate-CPU readers report no mixed callback
window. Six failed updates preserve the old selector, descriptor flags and
48 subsequent existing/fresh mapping decisions. Source descriptors are pinned
before allocating backups, so reusing a closed source number cannot validate
it accidentally. There is no added policy-call work. This is a userspace
update protocol with an experimental native mm owner, not general task-entry
routing or an atomic transition of arbitrary shared objects. The callback
must leave old bindings intact on failure; all selector writers use one owner.

The [generated-table lease follow-up](../archive/experiments/pp-process-versions/lease-analysis.md)
also copies incoming view descriptors before replacing selector 127. Inspection
found that copying afterward could use a different object if an incoming
descriptor aliases the selector. Preparation 01 was interrupted after controller
and worker compilation but before guest execution; it supplies no reproduced alias failure or KVM
claim. The corrected fixture uses copies above the selector and retains the
ordinary UID-1000 process contract. Its missing-export control tests cleanup
after a generated prepare helper acquires the view, while final program-ID
retirement detects a retained failed-view reference. This remains an object
reference protocol, not a general lifetime proof.

## Deriving outside the writer lock loses unrelated exports, 2026-10-16

The [PP live-evolution run](../archive/experiments/pp-process-versions/evolve-analysis.md)
repeats the writer-ownership trap one operation earlier. Both writers derive
immutable replacements from the selected denial view. One imports a new
memory policy; the other reloads an unchanged scheduler arithmetic export.
Serializing only selection and object rebinding still lets the later whole
view restore stale memory bindings. Native and compiled KVM controls each
lose 8 memory updates and produce 20 wrong requested-policy decisions. The
native control refreshes its single-export view rather than loading the
compiled scheduler body.

RT now includes derivation in the same writer critical section. Each
composition reads the current selection, keeps its unaffected graph references,
and then selects and applies the new view. All 8 evolved selections per guest
retain the requested memory version; the compiled table also keeps the new
scheduler program ID. Both completion orders occur in the compiled first pair.
Failed composition leaves the selector alone; a prepared view whose callback
refuses without modifying objects restores the old selector and close-on-exec
flag. The existing closed-source-number regression still passes.

Raw `results/pp-evolve-20261016-01/` initially samples only the old policy in
its reader thread. `results/pp-evolve-20261016-02/` requires a final new-policy
window as well; no product code changes between these pairs. These bounded
observations do not prove every interleaving. Object rebinding still uses the
experimental native VMA owner. The manager's request map shares the writer
owner, import descriptors stay stable, and ordinary policy calls take no new
lock or lookup. Publication privilege and the callback's no-change-on-failure
contract remain in force; general object rollback is not supplied.

## Object creation can retain a refused view, 2026-10-16

The [PP construction run](../archive/experiments/pp-process-versions/creation-analysis.md)
exercises the other user of the selected descriptor: a constructor. While an
update owns the writer lock and has selected its candidate, a second thread
creates four VMAs. The callback then refuses without modifying the old objects.
Restoring the old selector leaves those new objects carrying the rejected
view's operations. Native and compiled KVM each reproduce 48 such objects and
32 wrong policy decisions; some versions agree on individual inputs. The
objects still hold valid code leases, so this is a rollback-semantics failure,
not evidence of memory corruption.

RT's C creation client shares the existing process owner with updates and
composition. The same six version transitions then retain no rejected-view
objects, on both refusal and success. Constructors execute as UID 1000 with
no capabilities. Each mode checks 192 real split requests, 96 alias and 96 COW
observations per guest. An anonymous-object binding refusal preserves errno
and permits subsequent construction; all three compiled policy IDs retire.
Raw: `results/pp-creation-20261016-01/`.

The owner protects cooperating construction and binding, while callbacks own
partial-allocation cleanup and successful publication. Existing objects retain
their own leases. This adds no ordinary-call lookup or lock and does not add
automatic kernel attachment or rollback of arbitrary shared objects. Both
processes rendezvous after each refusal/success pair; individual refusal
snapshots are not a simultaneous two-process observation. Existing C/C++
update and composition regressions also pass after factoring the owner lock.
