# Plan Review

Review round: 1 of at most 3
Reviewer posture: fresh, read-only review against the selected RQ, current implementation path, canonical evaluation promise, and grounded closest-work map
Verdict: **BLOCKED — the current plan can produce a clean positive result without testing Linux-object migration or retired-Linux-path elimination.**

## Required Checks

| Review concern | Judgment | Reason |
|---|---|---|
| Scientific validity | **Blocking defect** | The planned post-cutover path still runs native CELL semantics, schema conversion, validation, and commit logic for every eBPF call. Freezing one provider-local foreground counter therefore does not establish that transition semantics or the relevant native implementation path retired. |
| Paper-value admission | **Blocking defect** | The object is created by the project’s new CELL UAPI and the workload is a project-authored CELL worker. It is neither an already-live Linux-owned object nor a real existing unmodified application, so the run is dependency/supporting evidence for a prototype runtime, not a decisive RQ3 experiment. |
| Baseline/protocol fairness | **Blocking defect in causal discrimination, not baseline count** | Citation-only treatment of K42, PROTEOS, Bento, and BPF Map Tracing is reasonable for this safety-only run, and no extra numerical main baseline is required. However, the plan itself identifies serialization around a custom object as the strongest competing explanation and then uses one worker, one vCPU, fixed batches, and one object mutex. It has no control or engagement criterion that rules out quiescent serialization. |
| Oracle and correctness | **Blocking defect** | The sequential checker folds the nucleus-generated audit log rather than reconciling an independent invocation/response history. It can miss returned operation classes (notably GETs), and the retirement oracle observes only provider foreground commits. The injected BPF fault is side-effect-free before authoritative commit, so the pass condition demonstrates retry/failover, not rollback from partially changed provider state. |
| Real command and completion | **Blocking defect** | `RUN_ID=<id> make kvm-test` runs one boot, while the completion rule requires 20; no exact full-matrix or analysis command is supplied. Twenty identical fixed schedules have no declared coverage interpretation. Requiring both dirty flags to be false is currently impossible for the implementation-under-test and is not a scientific completion condition. The TLA+ control is also described as executable only “once TLC is available,” with no command or output path. |

## Blocking Defects And Necessary Repairs

### 1. The measured provider does not own the claimed transition semantics after cutover

Evidence:

- The plan promises transfer of “actual transition semantics and heterogeneous state” at lines 22–25, but defines the proposed method as “nucleus-owned authoritative transitions” at lines 88–90.
- In the current real path, `kernel/kernel/ebpfos/object.c:268–299` decodes the provider state, executes native `ebpfos_cell_expected()` for every native **and eBPF** call, runs the BPF program, and rejects any result unequal to the native result.
- `kernel/kernel/ebpfos/object.c:510–530` performs the state encode, authoritative commit, delta capture, and rollback capture in native C. `kernel/kernel/ebpfos/object.c:862–872` also performs schema migration/encoding in native C before the candidate runs.
- The proposed retirement metric at plan lines 53–58 and 116–119 freezes only each provider’s `foreground_commits`; it does not count these native semantic, state, migration, or commit paths, all of which remain active after “retirement.”

Why this blocks: a positive run can show safe dispatch to pure BPF checkers while the native nucleus continues implementing the object. That is precisely the “another dispatch-hook framework” explanation the plan claims to test, and it cannot support provider retirement or implementation/state ownership transfer.

Necessary repair:

- Make the post-cutover provider—not a native reference function—the owner of the concrete state and transition computation. The nucleus may enforce generic capability, epoch, atomic publication, audit, and recovery invariants, but it cannot execute CELL-specific transition semantics or schema encode/decode on the measured foreground path.
- If native shadow validation is retained as a control, disable and retire it for a separately measured post-cutover suffix; it cannot be mandatory in the suffix used for the retirement claim.
- Declare the exact native path closure that is supposed to retire, enumerate every foreground/state/migration/commit entry in that closure, and make the zero oracle cover it. Add a detection-positive control in which one deliberate post-cutover retired-path call makes the checker fail; do not include that planted violation in the proposed-system result.

### 2. The experiment does not instantiate the selected RQ’s source object or application

Evidence:

- RQ3 asks whether a real unmodified application continues while **its live objects migrate** and retired Linux implementation paths disappear (plan lines 5–7).
- The test creates a new project-specific object through `EBPFOS_IOC_OBJECT_CREATE` (`cmd/ebpfos-stateful-test.c:365–405`) and wraps it in a new anon-inode with project-specific file operations (`kernel/kernel/ebpfos/object.c:639–682`). It never enrolls an already-live Linux regular file, socket, task, or other pre-existing Linux-owned object.
- The application is the project-authored `posix-cell-workload`, hard-wired to a “cell-like” FD plus command/ack pipes (`cmd/posix-cell-workload.c:2–29`), not a stock application or established workload.
- The plan concedes both limitations at lines 178–180 but still assigns a decisive role at lines 20–25.

Why this blocks: published K42/PROTEOS/Bento/BPF state-migration precedents already establish prototype object/component update mechanisms. A custom object that begins inside the new nucleus does not add the RQ3 evidence needed to distinguish this project: transfer out of a running commodity Linux implementation while an existing application object persists.

Necessary repair:

- Enroll an already-open, Linux-owned object reached through an unchanged existing Linux UAPI and keep a stock, version-pinned application or official workload using that same live object across cutover. A regular-file/inode/address-space path under an official fio/Filebench or stock utility protocol is the minimum credible first slice; a socket or coupled path may be stronger but is not required for this review.
- The CELL run may remain inside that revised plan as dependency/preflight for the runtime, but it must not be returned as the decisive experiment or paper result. If the real Linux-object path is not yet runnable, the correct outcome is that the decisive proposal is not ready—not promotion of the CELL dependency run.

### 3. The plan cannot distinguish concurrent migration from serialization

Evidence:

- The hypothesis claims concurrent calls and ordered deltas (lines 8–13 and 29–33), but the workload has one sequential writer/reader, the VM has one vCPU, and every object call and replacement stage uses the same object mutex (lines 124–127 and 176–180).
- The current controller opens a migration, sends one synchronous batch, waits for its acknowledgement, and then commits. This proves that deltas can be appended while a transaction is open, but not that bulk state transfer overlaps calls, that application operations overlap one another, or that a caller avoids stop-the-world quiescence.
- “Linearizability” with one sequential worker is vacuous, and 20 boots of the same fixed schedule do not repair missing concurrent histories.

Why this blocks: the plan names quiescent serialization as its strongest competing explanation (lines 59–62). If that explanation can pass every primary oracle, success and the competitor produce the same paper decision, failing paper-value admission.

Necessary repair:

- Use at least two genuinely concurrent application callers (or an established concurrent workload), enough vCPUs for overlap, and record invocation/response intervals.
- Force or verify mechanism engagement: operations must complete while migration/state copy is active; at least one non-empty ordered delta set must be replayed for every migration; the run must report migration-window call count and caller pause. A purely quiescent execution is invalid for this hypothesis.
- Include the simple quiescent/mutex replacement as a labeled control or ablation only if needed to show that the engagement checks distinguish it. No additional external main baseline is required.
- Replace identical-repeat counting with a declared schedule/stress matrix or seeds plus repetitions that actually vary overlapping histories. Any observed valid safety failure remains a falsifier.

### 4. The current oracle is circular/incomplete for exactly-once, rollback, and retirement

Evidence:

- The checker at plan lines 120–123 reconstructs a sequential model from the nucleus audit records. The current worker reports only aggregate completed write/read pairs, not a unique invocation/response record for each syscall.
- The current final checks equate `committed_writes` with the worker’s operation count, but do not require one committed GET for every returned GET. A run could omit a class of returned calls from the audit and still satisfy the stated aggregate model.
- Both the object status/digest and audit stream originate in the same nucleus whose commit path is under test. The worker’s read-after-write value is useful independent evidence, but it is not a complete exactly-once/linearizability history.
- The “retired provider zero” check counts only selected foreground commits and has no positive test for instrumentation blindness.
- The faulting BPF program is prohibited from helpers/maps and faults before the native commit. Therefore it cannot leave partially mutated provider-owned state or an external effect; retrying the operation on V2 tests failover from a pure failed computation, not transactional rollback of state.

Why this blocks: all primary safety properties can pass because the implementation supplies both the history and its oracle, or because the injected failure occurs before any rollback-worthy effect.

Necessary repair:

- Record an application-side invocation and response event with a unique operation ID for every call. Join it bijectively with the nucleus/provider commit history, require every invocation to have exactly one allowed response and every success to have exactly one commit, require no extra commits, and check real-time precedence with a standard linearizability checker/model. Recompute final state from the application-side inputs, then read it through the unchanged public interface.
- Define the expected operation counts by method, including reads, rather than checking writes alone. Keep the audit digest only as an integrity aid, not the independent ground truth.
- Expand retirement coverage as required in defect 1 and retain the detection-positive control.
- Inject at least one failure after candidate-private state has changed or after active-provider state has advanced far enough that recovery must replay/undo real state. If the architecture intentionally makes all providers pure and side-effect-free, rename this property to retry/failover and do not claim state rollback; the decisive RQ3 plan still needs a real stateful rollback case.

### 5. The execution agreement is not runnable as written

Evidence:

- `make kvm-test` invokes one QEMU boot. The plan gives no exact shell/workflow command that creates 20 unique runs, verifies every planned marker/oracle, or generates the target figure/table.
- Raw paths use wildcards rather than one frozen experiment directory or manifest of all repetitions.
- The repository and kernel necessarily contain the experiment implementation as uncommitted changes at this stage, yet lines 147–150 require both dirty flags to be false. Worktree cleanliness is provenance metadata, not scientific validity, and this gate could force an unauthorized commit without changing the evidence.
- The TLA+ control has no available tool version, real command, completion rule, or raw path.

Why this blocks: the stated completion event cannot currently be executed or independently audited, and the clean-tree rule can prevent completion for reasons unrelated to the hypothesis.

Necessary repair:

- Give one exact preflight command and one exact full-run command/workflow that enumerate the declared schedules/repetitions with unique run IDs, preserve every raw log/status/config/source snapshot, and return nonzero if any semantic oracle or required cell is absent.
- Give the exact analysis/checker command and target output path used to join histories, recompute the primary result, and produce the planned timeline/table.
- Replace `dirty=false` as a pass gate with captured commit IDs plus the exact source diff/tree and built-artifact hashes. Dirty state may make provenance incomplete if it is not captured; it does not invalidate a correctly captured run.
- Either make the TLA+ counterexample control real now by pinning the tool/model, command, completion rule, and raw output, or remove it from this experiment. Do not block the real KVM experiment on an unavailable dependency.

## Approval Boundary

This review does **not** request more external baselines, broad subsystem coverage, performance claims, power-loss/DMA testing, or stylistic changes. The cited prior systems can remain citation/protocol comparisons, and a single real Linux-owned object is sufficient for this first slice.

A revised plan is approvable when it: (1) transfers real provider-specific semantics/state rather than continuously validating and committing them in native CELL code; (2) begins with an already-live Linux-owned object used by a stock application/workload; (3) exercises and proves non-quiescent concurrent migration; (4) supplies independent per-operation, rollback, and complete retirement oracles; and (5) has an exact runnable full command, analysis path, and scientific completion rule. Until then, the current CELL implementation is valuable dependency/preflight work but has no independent decisive RQ3 research result.
