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
`docs/implementation.md`; history goes in `docs/history/`. Traps and
toolchain facts learned the hard way go in `docs/lessons.md`: read its "Must
read" section before starting. Update the existing lesson when a trap
recurs; add a file and index entry in the same commit only for a genuinely new
problem. Merge records of the same problem while preserving their content.

## Git workflow and roles

- `main` only, no branches or worktrees. Many agents share this checkout:
  stage explicit paths (never blanket `git add`), never stash, reset or
  overwrite another agent's uncommitted work, and commit+push each verified
  step. Before pushing, run `git pull --rebase`. If `.git/index.lock` is older
  than 10 minutes and no Git process is running, remove it and continue;
  never wait on a stale lock.
- The `kernel` submodule (`eunomia-bpf/ebpfos-linux`) is pinned; push a kernel
  change before the parent gitlink. Don't touch credentials.
- `docs/implementation.md` lists who is working on what. Anyone may change any
  file the work needs; coordinate through committed files, not by waiting.

## Safety invariant

- Never weaken verifier semantics and never build a project-specific verifier,
  interpreter, JIT or code cache. The approved verifier extensions are the
  generic, upstreamable typed-pointer-store rule (operator, 2026-10-10) and
  kfunc-style argument contracts for compiled global functions (operator,
  2026-10-12), both in `docs/idioms/memory-model.md`; they only add checks and
  change no budget. On 2026-10-25 the operator also approved narrowing what
  the verifier proves, by options A–F in `docs/design/verifier-scope.md`. Option E, the protocol-bounded loop rule, is the only rule that
  accepts more programs. Narrowing never inserts checks, and each function
  records the options it relies on. Other
  kernel changes are limited to the
  policy-free L1 substrate in `docs/design.md` and should be upstreamable.
  Raising verifier budgets, forking verifier analyses, or rewriting bytecode
  to hide structure from the verifier is not a fix for a rejection.
- Add no run-time checks to any version. Nothing runs on the call path that
  the original Linux function did not run; every check happens at link time
  (operator, 2026-10-15, 2026-10-17, 2026-10-25).
- Report real compiler/verifier identities and raw failures honestly — never
  hide limitations, claim an unexecuted experiment, or promote a bounded check
  to a proof.

## Product architecture

The architecture is `docs/design.md`. Its end state is fixed: all kernel code is compiled, statically verified eBPF, except single-instruction KOperations (operator, 2026-10-25). The documents in `docs/design/` record the current staged plan (index: `docs/design/README.md`). Dyn link of the running kernel comes first. Until a function's verified eBPF version exists, the function may run a native version built from source, which is counted as a staged exception. Native Linux also runs separately as the differential oracle.

The design is the frozen baseline. Change it only through a dated entry in `docs/design/changes.md`, recording the operator's words. Never rewrite the original text of `docs/design.md`. Implement only what it states.

## Work rules

- An unlowerable construct must not block other functions. A function the compiler cannot fully lower stays native as a whole, in place, called across the native boundary and counted in the declared native set. Never add a call per site (`docs/design/compilation.md`; P6).
- Fixing function by function is forbidden (operator, 2026-10-15, 2026-10-25). Work in three steps:
  1. Rank all whole-image failures by class, largest first, in one table.
  2. Fix each class with one generic compiler rule, or with one generic, upstreamable verifier rule.
  3. Accept a fix only by its whole-image gain.
- The headline in `docs/design.md` is fixed. Do not redefine it.
- Before committing a compiler or framework change, run it on the frozen in-place name lists: the 3,707 names of 2026-10-19 and the latest census. Report any losses. Do not commit a change that loses names without a stated reason.
- An experiment directory holds a config, the results CSV and `analysis.md`. Code goes into the shared tools (`tools/`, `runtime/`).
- Regenerable caches and scratch go in `/var/tmp` on the node disk, at most 40 GB per lane. The disk guard may remove them after 12 hours idle. Inputs you will reuse (loaders, frozen inputs, prepared images) stay under `/workspaces`.
- Start a memory-heavy job (kernel link, full compile, census, KVM guest) only when at least 6 GB is available (`free -g`). Otherwise do other work and retry. Run at most one kernel link per lane at a time.
- Start every commit subject with the lane name and a colon.
- After 3–6 hours without clear progress, stop and review the route.

## Execution evidence

Execution claims require a real KVM run (host builds and mocks are
diagnostics) with raw output under `results/<run>/` (untracked). Every
`results/<run>/` needs a committed analysis that cites it (what was run, what
it shows); small key data (tables of counts, verdicts, timings) is extracted
as CSV of at most 1 MB and committed next to that analysis. Raw output is
deleted only after its analysis and extract are pushed. Add no check,
gate, signature, identity binding or provenance list that does not protect a
real safety property or catch a real observed bug; delete such checks when
found.
