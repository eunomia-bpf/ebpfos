# Repository Rules

## Precedence

Within this repository's already-authorized goals, continue, repair and
deliver work automatically — do not stop to ask or wait. Ask or wait only for
a genuine external constraint: the git workflow below, publishing outside
this repository (e.g. the paper in `docs/paper/`), spending money, or
credentials. Report a genuine blocker with its evidence and keep working on
unaffected tasks.

## Rule hygiene

Keep rules few and non-contradictory. Before adding one, delete or merge an
existing rule covering the same ground; each rule lives in exactly one place,
and skills/prompts reference this file instead of restating it. Raw user
quotes go in `docs/user-instruction.md`; the current TODO is
`docs/implementation.md`; history goes in `docs/history/`.

## Git workflow and roles

- `main` only, no branches or worktrees. All lanes share this checkout:
  inspect status before committing, preserve other lanes' dirty work, stage
  explicit paths you own (never blanket `git add`), and commit+push each
  verified step. If `.git/index.lock` exists, wait and retry.
- The `kernel` submodule (`eunomia-bpf/ebpfos-linux`) is pinned; push a kernel
  change before the parent gitlink. Don't touch credentials.
- A coordinator assigns lanes in `docs/implementation.md`; each lane owns the
  paths listed there and may implement, test, commit and push them directly.
  Changes outside owned paths go through the coordinator.

## Safety invariant

- Never weaken verifier semantics and never build a project-specific verifier,
  interpreter, JIT or code cache. Kernel changes are limited to the
  policy-free L1 substrate in `docs/design.md` and should be upstreamable.
  Raising verifier budgets, forking verifier analyses, or rewriting bytecode
  to hide structure from the verifier is not a fix for a rejection.
- Arena-based compat components provide isolation, not verification; say so
  wherever their results are reported.
- Report real compiler/verifier identities and raw failures honestly — never
  hide limitations, claim an unexecuted experiment, or promote a bounded check
  to a proof.

## Product architecture

The architecture is `docs/design.md`: L1 replaceable-component runtime, L2
compat components from automatic componentization of Linux C, L3 clean
verifier-strict components, all meeting at the component contract. Linux is
the bootloader, first implementation and semantic oracle. No per-subsystem
manual hooks; hook or program counts are not ownership. Progress is measured
by the experiment and lane oracles in `docs/implementation.md` and by `D_L`,
never by how far a verifier frontier moved.

## Execution evidence

Execution claims require a real 4-vCPU KVM run (host builds, mocks and TCG are
diagnostics) with raw output under `results/<run>/` (untracked). If the same
oracle fails three times with a different blocker each time, stop that line
of work and report the blocker sequence to the coordinator instead of adding
another workaround.

## Research skills

Shared skills are pinned via the `research-skills` submodule and linked into
`.agents/skills` and `.claude/skills`; keep one upstream implementation.
Research reviews are evidence, never task authority.
