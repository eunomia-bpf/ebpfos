# Repository Rules

## Precedence

Within this repository's already-authorized goals, continue, repair and
deliver work automatically — do not stop to ask or wait. An incomplete
status report, a failed attempt, or an idle worker is not completion; resume
the highest-value authorized next step yourself. Ask or wait only for a
genuine external constraint: the git workflow below, publishing outside this
repository (e.g. the paper in `docs/paper/`), spending money, or
credentials. Report a genuine blocker with its evidence and keep working on
unaffected tasks; invent no other waiting period, preflight, or gate.

## Rule hygiene

Keep rules few and non-contradictory. Before adding one, delete or merge an
existing rule covering the same ground; each rule lives in exactly one
place, and skills/prompts reference this file instead of restating it.
Automation/runner scripts stay minimal (~50 lines, entrypoints ~20), with no
hidden penalty mechanism or extra gate. Historical narrative, dated incident
notes, and raw instruction quotes belong in `docs/user-instruction.md`
(verbatim log) and `docs/implementation.md` (current TODO/evidence), not
here.

## Git workflow and roles

- `main` only, no branches or worktrees. Inspect status before committing,
  preserve unrelated dirty work, stage explicit paths (never blanket
  `git add`), and commit+push each verified step immediately.
- The `kernel` submodule (`eunomia-bpf/ebpfos-linux`) is pinned; push a
  required kernel change first, otherwise keep it in the parent repo. Don't
  regenerate a patched kernel during normal builds, and don't touch
  credentials.
- Local OpenCode models implement and test; the coordinating model (assistant
  or equivalent) plans, dispatches and reviews — a preference, not a hard
  boundary. Any agent may implement, test, commit and push directly to keep
  genuine progress moving; all agents have full tool access.

## Safety invariant

Never weaken verifier semantics, and never build a project-specific BPF
verifier, interpreter, JIT, or runtime code cache — freeze and admit
components through the pinned upstream Linux verifier/x86_64 JIT (design
evidence: [docs/tmp/20260906-verifier-semantics-review.md](docs/tmp/20260906-verifier-semantics-review.md)).
Modifying the upstream verifier itself is allowed when it helps verify
actually-executed canonical eBPF, not license for a separate
project-specific verifier or JIT. Report real compiler/admission identities
and raw failures honestly — never hide limitations, claim an unexecuted
experiment, or promote a bounded model check to a full proof.

## Product architecture

- eBPFOS replaces every OS object's implementation behind a common component
  model — not a collection of `xxx_ext` hooks — while unmodified apps keep
  running; a replacement preserves the object's stable identity and
  application-visible state, never amplifies authority, and linearizes
  in-flight operations within one epoch.
- Minimize the `ebpfos-linux` delta: componentization, manifests, admission
  and orchestration stay in the parent repo/generated artifacts; change
  Linux only for the smallest policy-free substrate that can't live outside
  it. Add no new concept or check duplicating an existing runtime fact,
  type, verifier result, or lifecycle boundary without a concrete failure
  the existing model can't represent.
- The LLVM pass sidecar is the sole authority for object identity, bounds,
  mutability and provenance; writable pointers derive only from an admitted
  arena/map root, `bpf_rdonly_cast` stays read-only, and Python packages the
  sidecar output without ever inferring pointer identity or retagging a
  scalar. Non-returning effects use a generic verifier terminal-call flag
  bound to an admitted KOperation/portal identity — never a name allowlist
  or verifier bypass.
- Native donor Linux is allowed only pre-handoff; afterward every OS
  semantic is canonical eBPF or verifier-proven KOperation, with no
  permanent native fallback or manual kprobe/ftrace/static-call hooks.
  Workload order: nolibc continuity (getpid/write/UART/IRQ/counter + donor
  reclaim) → successor `busybox echo` → `busybox sh -c 'echo EBPFOS; cat
  /hello'` → virtio block/network/DMA/IOMMU.
- `make kvm-test` on a real 4-vCPU KVM guest is the canonical completion
  gate (host compilation, mocks and QEMU TCG are diagnostics, not
  evidence); preserve raw output under `results/`. Batch implementation
  toward one milestone and run the gate once per milestone — docs, plans
  and evidence-only commits are not progress. Terminal bar: all 34 roles
  and hardware roots reachable with `unknown=0`, `native_fallback=0`,
  `donor_references=0`.

## Research skills

Shared skills are pinned via the `research-skills` submodule and linked into
`.agents/skills` and `.claude/skills` — keep one upstream implementation,
don't restate it elsewhere. `ebpfos-milestone-delivery` is the only
non-vendored skill and lives in `.agents/skills` only. Continue the existing
BUILD_AND_EVALUATE work and paper in `docs/paper/` without bootstrapping it
or invoking `iter-refine-ideas` implicitly; research reviews are evidence,
never an acceptance guarantee or task authority.
