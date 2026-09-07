# Repository Rules


## Current Agent Division (2026-09-07 UTC)

Latest user direction: "是不是应该 assistant gpt6 负责高层次规划, opencode 负责干脏活".

- assistant `assistant model`, reasoning `max`, owns high-level planning, architectural
  judgment, outcome-level task dispatch, and review of real code/test/KVM
  evidence. OpenCode with the existing local models owns implementation,
  debugging, builds, integration tests, and validated commit/push steps.
- Execution agents choose their local models, collaboration, concrete repair
  methods and validation from evidence. Do not turn the planner's suggestions
  into granular repair mandates, fixed model counts or per-model budgets.
- This supersedes both Opus as the default planner and the earlier requirement
  that every implementation worker use Astra. If Opus is used as an available
  coordination fallback, it coordinates rather than writing code.
- Preserve correctly running work and avoid duplicate responsibility processes.
  A failed cloud call must not stop local implementation or create a three-hour
  wait. Report the actual active model and availability, and use the existing
  local execution chain while the cloud route is unavailable. Existing
  credentials remain in place; do not copy or refresh them to switch roles.
- Express this division in prompts. Keep a reusable Workspace runner at most
  50 physical lines including fallback and project entrypoints at most 20;
  runners do only necessary launch/resume plumbing, not scripted model roles,
  partitions or budgets. Do not move unnecessary complexity into another helper.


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

## Verifier and Agent Update (2026-09-06)

The completed assistant model/max verifier design review is in [docs/tmp/20260906-verifier-semantics-review.md](docs/tmp/20260906-verifier-semantics-review.md). Read it as evidence and a candidate design, then choose the implementation and validation autonomously.

User: "我觉得改 verifier 也行, 你具体思考一下怎么做, 和底下的 agent 说.
底下的 agent 也需要用 gpt6 astra".

- Modifying the existing Linux BPF verifier is authorized when it helps verify
  the actual executed canonical eBPF and advance BusyBox. A small Linux delta
  remains preferable; it is not an absolute ban on verifier changes. This
  permission does not call for a separate project-specific verifier or JIT.
- The current division above supersedes this earlier model assignment:
  assistant `assistant model` plans and reviews; local OpenCode models implement and test.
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
- Fail closed, but keep verification proportional to the risk and milestone.
  Verification supports implementation; it does not replace it.
- Commit and push each coherent change as soon as it closes an observed
  load-bearing blocker under focused validation; leave failed experiments and
  temporary diagnostics uncommitted. Run the one clean authoritative KVM gate
  only after the complete workload milestone. If a Linux change is truly
  required, push it first; otherwise commit only the parent toolchain/artifacts.

## Product Path and Boundaries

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
