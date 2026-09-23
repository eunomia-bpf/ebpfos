# Repository Rules


## Execution and Continuation (2026-09-08 UTC)

Latest user direction authorizes repairing artificial stoppage and prioritizes
completing useful authorized work. This supersedes earlier coordinator-only
and mandatory-local-model assignments, including historical prompts and notes.

- assistant normally handles high-level planning, architectural judgment, dispatch,
  and review; prefer available local OpenCode models for implementation and
  verification. These are preferences, not exclusive permissions. assistant may
  implement, debug, test, commit and push directly when local models are
  unavailable or the existing chain cannot make progress.
- Preserve genuine active implementation and avoid competing writers to its
  source. Use the supervisor for independent useful work and review; do not
  restart a healthy worker just to change its model. Choose models and repair
  methods from availability and concrete evidence, without fixed role counts
  or per-model budgets. Keep credentials in place.
- Continue while a useful authorized next step remains. An incomplete status
  report, failed experiment, model error, response limit, or exhausted worker
  is not completed delivery. Recover an unjustified stop and continue the
  existing chain; do not add a waiting period when recovery is already possible.
  For unattended idle detection, ten minutes without real progress is the
  recovery threshold. Once this session is active and no effective writer owns
  the next source change, continue useful authorized work immediately. Never
  end the turn merely because the latest progress is less than ten minutes old.
  Process existence or repeated retries alone do not establish progress.
- Preserve real authorization boundaries and unrelated data. A dirty tree is
  not a blanket stop: inspect ownership, preserve unrelated changes, validate
  the owned change and stage explicit paths. If a step is genuinely blocked,
  state its evidence and continue independent authorized work that remains.
- Keep reusable Workspace runners at most 50 physical lines including fallback
  and project entrypoints at most 20. Use necessary launch/resume plumbing only;
  add no penalty mechanism, hidden helper, or new gate to enforce continuation.


- eBPFOS is not a collection of `xxx_ext` policy hooks. Its target is a common
  component model that can replace the implementations behind every OS object
  while unmodified applications continue to run.
- The stable object identity and its application-visible abstract state outlive
  any implementation. A replacement must preserve abstract state, not amplify
  authority, and linearize every in-flight operation entirely in one epoch.
- `make kvm-test` is the canonical executable gate. Host compilation, mocks,
  QEMU TCG, and successful attachment without a real operation are diagnostics,
  not completion evidence.
- Kernel sources live in the `kernel` submodule and are pinned to
  `eunomia-bpf/ebpfos-linux`. Do not regenerate a patched kernel during normal
  builds.
- Preserve raw KVM output under `results/`. Missing tools, unavailable KVM,
  verifier failures, guest failures, timeouts, and absent oracles are hard
  failures.
- Claims measure application continuity, state correctness, authority, and the
  covered workload's remaining calls into retired Linux implementations. Hook
  count and source coverage alone are not system replacement evidence.

## Research skill integration (2026-09-08)

- Shared research skills are pinned in the `research-skills` Git submodule and
  discovered through relative links in `.agents/skills` and `.claude/skills`.
  Keep one upstream implementation; preserve the local milestone skill.
- Continue the existing BUILD_AND_EVALUATE work and paper in `docs/paper/`.
  Do not bootstrap, migrate the paper or invoke `iter-refine-ideas` implicitly.
  Research reviews are evidence, never acceptance guarantees or task authority.
- Current user instructions and this repository's execution, publication and
  scientific boundaries override conflicting imported workflow defaults. Keep
  real compiler/admission identities and raw failures; do not hide limitations,
  claim unexecuted experiments or promote bounded model checks to full proofs.
  Do not introduce model, review, dirty-tree or provider waiting gates. The
  existing infrastructure runner belongs to spark-manage; add no scheduler.

## Verifier and Agent Update (2026-09-06)

The completed assistant model/max verifier design review is in [docs/tmp/20260906-verifier-semantics-review.md](docs/tmp/20260906-verifier-semantics-review.md). Read it as evidence and a candidate design, then choose the implementation and validation autonomously.

User: "我觉得改 verifier 也行, 你具体思考一下怎么做, 和底下的 agent 说.
底下的 agent 也需要用 gpt6 astra".

- Modifying the existing Linux BPF verifier is authorized when it helps verify
  the actual executed canonical eBPF and advance BusyBox. A small Linux delta
  remains preferable; it is not an absolute ban on verifier changes. This
  permission does not call for a separate project-specific verifier or JIT.
- The current division above supersedes this earlier model assignment:
  assistant normally plans and reviews and local OpenCode models implement and test;
  direct assistant implementation is permitted under the continuation rules above.
  Preserve correctly running work and report actual model availability.
- Internal agents decide the concrete verifier/compiler approach and validation
  from evidence. Earlier preferences must not block the user's new permission.

## Git Discipline

- The eBPFOS parent repository is `main`-only. All agents and helpers must stay
  on `main` in the single authoritative worktree; never create or switch a
  branch or worktree. Inspect status before committing, preserve unrelated
  dirty work, stage explicit paths, and commit and push every verified
  load-bearing step immediately.
- The kernel submodule is a separate pinned repository. Parent `main`-only
  development does not merge the eBPFOS kernel line into upstream Linux
  `main`.

## Milestone Delivery

- Prioritize irreversible, load-bearing product milestones over micro-proof
  slices. Choose a milestone that removes a demonstrated blocker to sustained
  execution, exact rollback, application continuity, or donor retirement, and
  batch all dependent implementation changes needed to reach it.
- Use focused incremental builds and tests while developing the batch. Do not
  run a fresh full authoritative rebuild for each instruction, portal, field,
  state access, preflight, or other micro-step. Run exactly one fresh
  authoritative source-to-real-4-vCPU-KVM gate after the bundled milestone is
  implementation-complete.
- Documentation, plans, ledgers, marker formatting, repeated negative tests,
  and evidence-only commits are not significant product progress.
- While `execution_ready=0`, do not add another bounded preflight merely to
  lengthen the trace. Every change must directly remove a demonstrated blocker
  to sustained execution, rollback, application continuity, or donor
  retirement.
- Fail closed on actual compiler, admission and workload failures. Keep
  verification proportional to the change; reuse applicable evidence and do not
  add redundant preflights or repeat successful checks without a changed input,
  new failure or unresolved concern. Verification supports implementation; it
  does not replace it. Instruction-only repairs do not require a kernel/KVM run.
- Commit and push each coherent change as soon as it closes an observed
  load-bearing blocker under focused validation; leave failed experiments and
  temporary diagnostics uncommitted. Run the one clean authoritative KVM gate
  only after the complete workload milestone. If a Linux change is truly
  required, push it first; otherwise commit only the parent toolchain/artifacts.

## Product Path and Boundaries

### Minimal concepts and checks (2026-09-22)

User: "以后明确记录, 不允许加任何额外的概念和 check, 记录到对应的文件".

- Do not add an identity layer, role, contract, digest, gate, manifest field,
  or validation pass when an existing runtime fact, type, verifier result, or
  lifecycle boundary already expresses the same property. New concepts and
  checks require a concrete failure that cannot be represented by the existing
  model; otherwise reuse the existing fact or delete the duplicate layer.
- Prefer one routing authority and the smallest ABI. Independently verified
  programs are addressed directly as entrypoints and published by FD in an
  epoch; do not re-express the same selection as component identity, role type,
  method id, and multiple content or contract digests.
- Validation must guard a real trust or correctness boundary. Do not hash or
  cross-check locally generated artifacts merely to prove that one stage read
  the file another stage just wrote. The upstream verifier validates the
  actual program submitted for loading; publication uses that admitted program
  FD. Add no parallel "verified bytes" identity unless a demonstrated external
  substitution boundary makes it necessary.
- When simplifying an existing path, delete obsolete producers, consumers,
  fields, fixtures, and tests. Do not preserve a redundant concept under a new
  name or replace one mandatory gate with another.

- Minimize the `ebpfos-linux` delta. Keep componentization, LLVM/source
  transformation, manifests, generated roots, admission, orchestration, and
  workloads in this parent repository or generated artifacts. This includes
  ordinary state initialization, portal ABI classification, resource caches,
  allocator layout, and root tables. Change Linux
  only for the smallest general, policy-free execution or privileged-effect
  substrate that cannot live outside it; never add workload, syscall,
  subsystem, vector, device, driver, or policy special cases. Prefer upstream
  interfaces and generated tables, and remove obsolete experimental hooks.
- Make ordinary expansion a Kconfig/source input to the generic LLVM
  componentizer and KOperation backend. Unsupported semantics must fail closed
  and be implemented once in the generic toolchain/backend, never as
  workload- or subsystem-specific Linux code or a manual hook.
- Treat the LLVM pass sidecar as the authority for object identity, bounds,
  mutability, and provenance through arguments, returns, stack copies, and
  object copies. Derive writable pointers only from an admitted successor
  arena/map root, keep `bpf_rdonly_cast` read-only, and fail compilation when
  uniqueness, bounds, or write authority cannot be proved. Python may
  authenticate and package the sidecar but must never infer pointer identity
  or retag a scalar. Prefer upstream BPF arenas and verifier-aware graph
  containers/iterators where their contracts match; never reinterpret an
  arbitrary Linux list or tree as one.
- Model non-returning effects with a generic verifier terminal-call flag. A
  verified terminal call has no fall-through CFG edge, but ordinary infinite
  loops remain rejected. Bind terminal authority to a distinct admitted
  KOperation/portal identity and exact generated bytes, require its root-only
  terminal capability, and reject it with active locks, RCU/preemption/IRQ
  critical sections, or unreleased references. Never use function-name or
  workload allowlists, a verifier bypass, or a shared fall-through operation's
  identity for terminal semantics.
- Native donor Linux is allowed only before handoff. Afterwards, every accepted
  OS semantic is canonical eBPF or verifier-proven, hash-bound KOperation; native
  code is limited to the generated policy-free root executor and verified
  privileged-effect emits. Donor C/assembly policy fallback and kprobe, ftrace,
  static-call, or manual subsystem/syscall/vector/driver hooks are forbidden.
- Deliver workloads in this order: Linux-tree nolibc ELF continuity with
  `getpid`, `write("EBPFOS_ALIVE")`, UART, IRQ, a user counter, and donor app-page
  poison/unmap/reclaim; successor-launched `/bin/busybox echo EBPFOS` through
  successor initramfs/VFS/exec/MM/write/exit_group; then
  `busybox sh -c 'echo EBPFOS; cat /hello'`; only then virtio block/network and
  DMA/IOMMU. Clock/tk_core and broad timekeeping do not block the first workload.
- Different-digest replacement and exact rollback are retained as previously
  pushed regression evidence, not rerun as a blocker for every new workload.
- Do not implement an eBPFOS-specific BPF verifier, interpreter, JIT, or runtime
  code cache. Before handoff, compile every manifest-reachable canonical
  component with the pinned upstream Linux BPF verifier and x86_64 JIT, freeze
  the result, and admit it by component/ABI/root/portal identity, CPU features,
  verifier/JIT build identity, and exact emitted bytes. Post-handoff compilation
  may use only a generated, metered portal to an isolated donor compiler
  service; that service owns no OS policy or workload state, and its output must
  pass admission before publication. Report this phase as donor-assisted with
  `zero-donor=false` while keeping accepted business data paths at zero donor
  kernel entries. Retire the donor only by componentizing the upstream Linux
  verifier/JIT sources through the same source/LLVM-first path, never by writing
  substitutes.
- After the complete workload chain, run exactly one clean real 4-vCPU KVM
  gate, commit its evidence under the same kernel-if-needed then parent order,
  and immediately continue. The terminal gate remains all 34 roles and hardware
  roots with `unknown=0`, `native_fallback=0`, and `donor_references=0`.
