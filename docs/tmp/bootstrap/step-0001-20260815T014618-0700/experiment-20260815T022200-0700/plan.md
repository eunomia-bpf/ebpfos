# Experiment Plan: RQ3 Live Continuity And Provider Retirement

> **Disposition: rejected as a decisive experiment.** The fresh plan review
> found that this custom CELL object can pass without transferring an
> already-live Linux object or retiring native object semantics. It remains a
> bounded dependency preflight for nucleus mechanics. The replacement plan
> uses an already-open tmpfs inode and stock BusyBox workload.

## Research Question

- RQ exactly as written in the paper: **Can real unmodified applications
  continue while their live objects migrate until the covered workload
  executes no retired Linux implementation paths?**
- Specific uncertainty tested here: Whether the eBPFOS nucleus can preserve one
  live capability object's identity, abstract state, authority, and
  linearizable operation history while concurrent calls cross native to eBPF
  V1, a different V2 concrete schema, a faulty candidate, and automatic
  forward rollback—and whether the retired native provider's foreground count
  then remains constant.
- Why the answer matters: This is the smallest operation-level test of the
  project's load-bearing mechanism. Hook attachment or a successful VM boot
  cannot answer it.

## Paper-Value Admission

- Planned role: **decisive** for the first mechanism slice; evidence toward,
  not a complete answer to, RQ3.
- Largest credible paper story this experiment could unlock: A running
  commodity-Linux kernel can transfer a live POSIX-reached object's actual
  transition semantics and heterogeneous state to verified eBPF providers
  while the original application capability remains valid.
- Strongest reviewer reject argument or load-bearing uncertainty addressed:
  The design is only another dispatch-hook framework whose state-migration and
  rollback claims disappear under concurrent real operations.
- Independent evidence added beyond existing runs and published results: The
  prior KVM run exercises stateless decision replacement. This run adds a
  stable FD/object/capability, ordered concurrent deltas, two concrete state
  layouts, per-call epoch audit records, an injected provider fault, transparent
  forward rollback, and a retired-provider counter.
- Why the result is not tautological, already settled, or dominated: K42,
  Theseus, PROTEOS, Bento, and BPF Map Tracing establish close precedents, but
  none is evidence that this Linux/eBPF nucleus enforces its stated object,
  authority, epoch, and failure invariants. Every oracle is derived from the
  application history or nucleus audit trail, not an installer success bit.
- Paper decision if positive: Retain the object/epoch nucleus as the systems
  foundation and expand to coupled real Linux objects; claim only this declared
  CELL-object path now.
- Paper decision if contradictory, mixed, or inconclusive: If history, state,
  authority, or retirement fails, redesign the nucleus before adding subsystem
  breadth. Flaky scheduling or incomplete audit coverage is inconclusive and
  requires repairing this same experiment, not weakening the oracle.
- Best alternative experiment and why this one has higher decision value:
  Adding more subsystem hooks would broaden source coverage but leave the core
  stateful-replacement claim untested. A performance benchmark is premature
  until semantic continuity is real.

## Expected And Alternative Outcomes

- Current expected answer: All returned calls occur exactly once in a monotone
  epoch history; the independent counter model and final digest agree; rights,
  PID, FD, inode, and object ID remain stable; the native and V1 foreground
  counters freeze after retirement; one faulty foreground mutation becomes an
  unobservable stutter followed by a successful V2 call in a fresh rollback
  epoch.
- Strongest competing explanation: Serialization around a custom object can
  make the test pass without implementing general graph replacement. A positive
  result therefore establishes only one-object mechanism feasibility, not
  cross-object composition, scalable migration, or Linux-wide extinction.
- Result that would contradict the expectation: Any lost/duplicated call,
  value/digest disagreement, mixed epoch, rights amplification, changed live
  identity, post-cutover retired-provider execution, exposed candidate fault,
  or rollback to pre-cutover state.

## Published Precedent And Real Assets

- Closest published protocol: K42 stable object indirection and state transfer;
  Bento's state-layout-changing filesystem update under concurrent writes;
  BPF Map Tracing's bulk-copy plus concurrent-delta migration; PROTEOS
  transactional hot rollback.
- Official system/model/data/benchmark/tool and version: Linux `v7.1.8` at
  `25c76bea853d0db65b51fb4697a47cbfd9e35e76`, eBPFOS kernel fork commit
  `4e9093d9b718f527f34a7cb7c0dedf9a48f18169` before this experiment's patch,
  QEMU 9.2.2 with host KVM, and the project's pinned config/initramfs path.
- What is reused: Linux BPF verifier/JIT, RAW_TRACEPOINT program lifetime and
  execution, anon-inode capability FDs, mutex linearization, and the existing
  real KVM build/boot/result path.
- Necessary deviations or custom glue: A minimal CELL contract, three pure BPF
  providers, an eBPFOS-unaware POSIX worker, a controller, and a history checker.
  These implement the mechanism under test rather than substitute a toy runner
  for an available authoritative implementation.

## Comparison

- Proposed system or method: Per-object eBPFOS epoch replacement with nucleus-
  owned authoritative transitions, snapshot plus ordered delta replay,
  immutable capability rights, audit records, and forward rollback.
- Main baselines and the competing position each represents: No numerical main
  baseline is needed for this binary safety hypothesis. K42/Bento/PROTEOS/BPF
  Map Tracing are protocol precedents cited rather than unfairly rerun on
  obsolete or narrower artifacts.
- Why each main baseline needs a matched run instead of citation alone: Not
  applicable; this experiment does not claim performance or superiority.
- Controls or ablations, labeled separately: The native-provider prefix is the
  same-object sanity control; existing stateless hook replacement is dependency
  evidence only; permission-amplification requests and the faulting provider
  are negative controls. The executable TLA+ model supplies missing-premise
  protocol counterexamples once TLC is available.
- Conclusion if each main baseline matches or wins: Not applicable. A later
  RQ4 experiment will compare overhead and disruption fairly.
- Information, tuning, and compute fairness: Every provider sees the same
  typed method, arguments, effective rights, epoch, sequence, and its own
  concrete state. The independent worker is unaware of provider transitions.
- Split or leakage rule when relevant: Candidate shadow calls cannot mutate
  authoritative state or expose results/effects. Only nucleus OP_COMMIT records
  a call, and the audit checker reads every committed sequence.

## Workloads And Metrics

- Real workloads or tasks: An independently exec'd static process retains one
  FD and performs controlled batches of POSIX `write(8)`/`read(8)` operations
  while the controller changes providers and injects a fault.
- Primary metrics: Binary history linearizability/exactly-once result; final
  abstract value and rolling digest equality; stable PID/FD/inode/object and
  capability rights; zero delta in retired-provider foreground commits; one
  transparent rollback into a fresh monotone epoch.
- Correctness check or ground truth: An independent sequential counter model
  folds every audit record by sequence. It recomputes state and the documented
  FNV-1a-style digest from sequence, epoch, method, argument, and result. The
  worker independently checks every read-after-write value.
- Repetitions, seeds, and uncertainty: One real preflight, then 20 fresh KVM
  boots. This is a deterministic safety test, so any valid failure falsifies
  the tested implementation. Scheduling varies naturally; later concurrency
  stress requires multi-worker histories.
- Cost estimate when material: One incremental kernel build plus roughly one
  second per KVM boot; raw output is below a few megabytes per repetition.

## Planned Runs

| Run group | Role | Workload | System/method | Repetitions | Decision consequence |
|---|---|---|---|---:|---|
| preflight | dependency | Full native→V1→V2→fault→rollback path | eBPFOS object nucleus in KVM | 1 | Establishes only that the real path executes |
| full | proposed | Same fixed operation schedule and complete audit history | eBPFOS object nucleus in fresh KVM boots | 20 | Any oracle failure contradicts the implementation expectation; all passes support the one-object mechanism slice |
| native prefix | sanity control | First 128 write/read pairs on the same live object | Native provider before cutover | Integrated | Grounds the worker/model and supplies the retirement counter frontier |
| denied authority + faulty provider | negative controls | Over-right derivation/replacement; foreground mutation fault | Enforcement and rollback paths | Integrated | Must cause no visible state/authority change except one fresh rollback epoch |

## Execution

- Authoritative command or workflow: `RUN_ID=<id> make kvm-test` from the
  superproject root. The target must build the pinned submodule and native BPF
  objects, build the initramfs, and invoke QEMU with `-enable-kvm -cpu host`.
- Real preflight case: One complete run with every planned stage and checker;
  no host-only or TCG substitute.
- Full completion rule: 20/20 terminal exit-zero runs, each containing KVM
  detection, the worker identity marker, all stateful stage markers,
  `EBPFOS_STATEFUL_SLICE_PASS`, and the aggregate `EBPFOS_TEST_PASS`. Each raw
  status must be completed and every source/kernel dirty flag must be false.
- Raw-result path: `results/rq3-stateful-preflight-*/` and
  `results/rq3-stateful-full-*/`.
- Checkpoint or recovery approach: Every boot is independent. Preserve failed
  logs/status unchanged; repair only an implementation or runner defect and
  rerun all affected repetitions.

## Interpretation

- Positive result: The object nucleus satisfies the tested single-object
  continuity, migration, authority, audit, retirement, and fail-stop rollback
  obligations in the declared KVM execution matrix.
- Negative or contradictory result: The first failing oracle identifies a
  missing protocol premise or implementation defect; do not broaden the system
  until it is explained.
- Mixed or inconclusive result: Missing records, non-engaged BPF providers,
  dirty/unreproducible sources, or runner failures invalidate or leave the run
  incomplete rather than count as evidence.
- Target paper figure or table: A five-epoch timeline showing worker calls,
  snapshot/delta frontiers, provider/schema, the hidden fault attempt, forward
  rollback, and the frozen retired-provider counters.

## Reproducibility Notes

- Software and data versions: Exact superproject and kernel commits, kernel
  release/config, QEMU command, and source status are captured per run.
- Config and seed notes: One vCPU, 512 MiB, fixed deterministic operation
  batches; no random seed in this first safety experiment.
- Known deviations: The CELL anon-inode is a real syscall/file object but not
  yet an enrolled Linux regular file. Per-object mutex serialization avoids the
  harder lock-free/multi-object schedule. Failures are provider fail-stop, not
  power-loss or unfenced external DMA/storage effects.
