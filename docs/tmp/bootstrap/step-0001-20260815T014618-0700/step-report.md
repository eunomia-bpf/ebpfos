# Bootstrap Step 0001

Timestamp: 2026-08-15T01:46:18-07:00
Phase: BOOTSTRAP
Current gate: EXPERIMENT implementation handoff
Status: complete

## Question And Entry

Can the user's whole-OS live-replacement objective be turned into one
load-bearing theory/system contract and a real KVM implementation path without
shrinking into subsystem extension points?

The gate read `docs/user-instruction.md`. The selected action preserves the
full target: unmodified applications, all replaceable OS logic, Linux as an
initial provider, a mathematical model, real production value, and an OSDI
best-paper/test-of-time evidence bar.

## Inputs And Method

- Audited `namei_ext` branches `agent/ebpfos-ops` and
  `agent/ebpfos-qemu` and their GitHub Actions runs.
- Created the private `eunomia-bpf/ebpfos` repository from the ops branch and
  retained the qemu branch as history.
- Forked `gregkh/linux` as `eunomia-bpf/ebpfos-linux` because the exact
  Linux 7.1.8 stable tag lives in that repository.
- Ran three independent read-only audits covering branch migration, kernel
  provenance, and the strongest architecture/novelty attack.

## Results And Raw Evidence

- `ebpfos/main` began at `b16180d3a3ed83c4fea74204c77639bcd7f036a4`.
- The kernel fork branch begins at Linux commit
  `25c76bea853d0db65b51fb4697a47cbfd9e35e76` and contains eBPFOS commit
  `308744ade689b45c526e366a884706a217c1c9ed`.
- The patched fork produced local `bzImage` and BTF-enabled `vmlinux`.
- Existing remote Actions never reached guest boot; BPF helper-header setup
  failed first, and the inherited QEMU path used TCG rather than KVM.
- The generated-libbpf include path and VFS guest oracle were repaired. Local
  run `results/bootstrap-kvm-20260815T020800Z/` then completed under KVM with
  exit code zero and all six declared pass markers, ending in
  `EBPFOS_TEST_PASS`. Its kernel identity is
  `4e9093d9b718f527f34a7cb7c0dedf9a48f18169`.
- The implementation audit rejects hook coverage as evidence of OS
  replacement. The current graph is global and flat, most implementations
  return decisions before Linux performs the mechanism, and state migration is
  not connected to per-object dispatch.
- The claim-oriented literature review rates same-claim risk as high: K42,
  Theseus, PROTEOS, Bento, and BPF Map Tracing already cover important pieces
  of live object/component replacement and concurrent state transfer. The
  remaining target is progressive ownership transfer out of commodity Linux,
  coupled with machine-checked graph refinement, authority conservation, and
  complete retired-provider evidence.
- The first executable TLA+ model completed TLC 2.19 model checking with 5,397
  generated and 2,772 distinct states, depth 19, no error in ten invariants or
  the declared abstract refinement property. This is bounded protocol evidence,
  not an unbounded theorem or a proof about the C implementation.
- A custom CELL object KVM run exercised stable capability identity, three
  schemas/providers, delta replay, and a fresh rollback epoch. Fresh experiment
  review rejected it as a decisive RQ3 result because the nucleus still owns
  CELL semantics and the source object is not an already-live Linux object. It
  remains a dependency preflight; the hardened rebuild is recorded below.
- The hardened runtime was rebuilt and run as
  `cell-runtime-hardened-preflight-20260815T100259Z` on two KVM vCPUs. It
  completed 1,026 audited calls and 513 writes across epochs 1--5, including
  native, BPF V1, BPF V2, a faulting provider, and a fresh rollback epoch. The
  immutable result directory records the dirty source states and SHA-256 hashes
  of both built artifacts; no fatal-kernel-log pattern was present.

## Scientific Impact And Decision

The root disposition adopts one principle: object identity and abstract state
persist; implementations may die. The project will model a component as a
contracted state machine and admit replacement only with abstract-state
preservation, authority non-amplification, per-call epoch linearizability, and
application trace refinement. Linux subsystem hooks remain temporary adapters.

The first decisive vertical-slice design is now an already-open tmpfs append-only
regular file held by a stock static BusyBox process. The same PID, FD,
open-file-description, and inode must survive transfer from the real tmpfs
implementation to map-backed eBPF V1 and V2 providers. Copy must overlap real
application calls on a multi-vCPU KVM guest; the fault provider must mutate its
private state before forward rollback; and the covered tmpfs body counters must
remain exactly frozen after cutover.

## Review, State Updates, And Next Action

`docs/idea-story.md`, `docs/design.md`, `docs/implementation.md`, and
`docs/evaluation.md` now record the frontier. Mandatory primary-source
literature grounding and the first formal-model audit are complete. The
bootstrap KVM preflight is closed, but that trace is feasibility evidence rather
than an RQ answer. The current completion boundary is a fresh latest-source CELL
dependency run, followed immediately by implementation of the real tmpfs
provider slice—not another round of hook coverage.

Three serial fresh reviews of the real-file plan are complete. The first two
blocked on false concurrency, an unobservable syscall history, incomplete
fault semantics, an overbroad semantic claim, ptrace ordering, stale-read
acceptance, and a non-independent mutation witness. The revised plan repairs
each issue. Round 3 approved the scientific design while correctly withholding
execution approval because the route, providers, tracer/checkers, and matching
formal extension are not implemented. The next step is implementation and CLI
smoke testing; no RQ3 preflight or result claim is permitted before that gate.
