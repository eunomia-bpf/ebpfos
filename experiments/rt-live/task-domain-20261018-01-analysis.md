# The same named pipeline in the real syscall execution domain

Raw: `results/rt-task-domain-20261018-01/`.

The preceding566-entry bulk replay leaves249 sleepable/native-entry refusals.
Select all23 actual syscall-named exports in that class,not a six-name pilot.
Use the existing `tools/rt.py source` and `tools/rt.py run --guest-jobs 2`
interfaces. No global refusal is relabeled or bypassed. This tests a caller
scope with a real sleepable Linux entry;226 interior functions remain outside
this domain. The batch frontend and task plan share the same guest pool.

The first two boots use the bulk replay's P image. Both compiled sessions fail
before selection because its BTF lacks `bpf_ebpfos_task_view_open`. Both terminal
exports were recovered;there are no applied bindings or execution credit. Rebuild all
23 original WK source units against the retained RT task image using explicit
source-image relocation and fresh complete admission. All23 compile,7 admit
and all7 emit. The other16 retain actual native-call permission refusals.
This is retargeting between different images,not a paired compiler regression.
[All outcomes and object/authority hashes](../../archive/experiments/rt-live/task-domain-20261018-01-data/outcomes.csv).

The shared source frontend now accepts `--native-inline-ir FILE.bc` and passes
that same retained real input through native lowering and entry preparation.
It also recognizes the existing compiler-input/image locations. Missing inline
definitions are not synthesized or replaced with successful bodies. Two initial
host invocations reject this unsupported flag before any guest;the repaired
command completes the scoped compile/verify/prepare pipeline. This is the
minimal generic missing frontend option,not a per-function adapter. No admission
gain is attributed to the option. All23 shared source/pool/report/cohort host
controls pass. [Command](../rt-component-runtime/README.md),
[controls](../../archive/experiments/rt-live/task-domain-20261018-01-data/controls.csv).

The final independent native/compiled KVM pair runs two process groups in one
compiled guest:one task view selects six filesystem syscall entries and one
keeps native selection. Seven emitted candidates and16 refusal rows are all
offered together. The shared service selects6→0→6→0 with no pending recovery.
`sync_file_range2` loads but L1 refuses its absent actual syscall-table entry;
a BTF/native symbol alone is insufficient for task selection. The six selected
names are fallocate,fchown,fdatasync,fsync,ftruncate andsync_file_range
(their `__x64_sys_` wrappers). Removable counters observe16 ordinary calls per
entry,96 total. Every positive count belongs to the two exec PIDs with the
compiled view;the native windows and co-running unselected group have no hits.
[Commands](../../archive/experiments/rt-live/task-domain-20261018-01-data/commands.csv),
[functions](../../archive/experiments/rt-live/task-domain-20261018-01-data/functions.csv),
[per-PID counters](../../archive/experiments/rt-live/task-domain-20261018-01-data/call-counts-pid.csv).

All six workload windows pass176 checks each,1,056 total. Five compiled/control
outputs match the separately booted native oracle byte for byte. The workload
uses ordinary userspace syscalls,error/no-op memory and credential requests,
and invalid-fd file operations. It does not enter a BPF test function or pass
program handles to an application. The two views preserve the existing data
layout and retain code leases through switch/rollback. This is bounded workload
and selection evidence,not individual function equivalence or a field-invariant
proof under arbitrary interleaving. No competing algorithms,usefulness result,
layout migration or joint state/effect rollback is established. PoCs5/6 remain
unaccepted with their timeboxes closed.
[Windows](../../archive/experiments/rt-live/task-domain-20261018-01-data/windows.csv),
[differentials](../../archive/experiments/rt-live/task-domain-20261018-01-data/differentials.csv).

All six names were already linked in previous task scopes:headline gain**0**.
The throughput improvement remains the preceding bulk step's5,991→7,409 repeat
activations/hour;this small run is not a new throughput estimate. Calls are
counted but individual differentials and median/tail per-call costs remain
unmeasured. Diagnostic counters are removable and do not describe the ordinary
call path's overhead. [Counts](../../archive/experiments/rt-live/task-domain-20261018-01-data/counts.csv).

Read the actual RT image's native registration set and the IDs in the16 real
verifier failures:all13 distinct blocked callees are absent from its8,518-entry
set. The P image used for the initial bulk replay has a larger native catalog
but lacks the task-view service. Neither image supplies both sides of this
cut. The shared diagnostic classifier now calls these native-call permission
failures explicitly;`do_mlock` in a name no longer mislabels them lock-state
failures. All17 final refusals retain their source reason and the later runtime refusal
errno as separate stages. The16 refused verification rows retain their actual
messages but their numeric verifier errno was not extracted before raw
retirement;it is explicitly not retained,not inferred from the catalog
-ENOENT acknowledgement. No filter,
registration,ABI,authority or verifier-budget check is loosened. The next image
integration needs the existing task substrate and the declared registered
native dependencies together;reusing an admission from the other image cannot
satisfy that obligation. [Native-set readback](../../archive/experiments/rt-live/task-domain-20261018-01-data/native-registry.csv),
[classes](../../archive/experiments/rt-live/task-domain-20261018-01-data/refusal-classes.csv).

Five actual boots occur:two failed-interface runtime boots,one23-object
admission guest,and the final native/compiled pair. Final runtime uses L1 Linux
7.1.8#6,image SHA256
`3d95e1249585bbca18e57c969cce8fa9687302404af4ab69c64b2ad4f2d15f2b`,
4 vCPUs/2GiB per guest;admission uses4GiB. Ubuntu Clang/LLVM18.1.3 and existing
limits remain. Actual frozen execution source hashes are recorded separately
from the later diagnostic extraction source;the pending launch-isolation change
is not part of these frozen runtime boots. The failed P image hash is recorded
alongside the final image. No whole-image batch,kernel change,new KOperation,
JIT,interpreter,code cache or timing study is introduced.
[Identities](../../archive/experiments/rt-live/task-domain-20261018-01-data/identities.csv).

The common source-union readback is**3,402 linked/244 witnessed**,unchanged by
this task step. [Current readback](../../archive/experiments/rt-live/task-domain-20261018-01-data/current-union.csv).

After `8ca85a0f6` pushed the evidence,retirement removes the current owned build
and raw roots:3,301 files/76,091,392 summed allocated path bytes (not measured
net freed space). No replay archive is retained. The completed table readback
remains23 offered,7 admitted,6 selected,96 calls and1,056 checks;common coverage
remains3,402/244 witnessed and**RT build trees0**. The compact refusal table now
separates verification origin from runtime catalog errno;the unextracted numeric
verifier errno is explicitly unavailable.
[Attempts](../../archive/experiments/rt-live/task-domain-20261018-01-data/attempts.csv),
[retirement](../../archive/experiments/rt-live/task-domain-20261018-01-data/retirement.csv),
[post-deletion readback](../../archive/experiments/rt-live/task-domain-20261018-01-data/post-retirement.csv).
