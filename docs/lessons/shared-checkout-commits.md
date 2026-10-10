# Concurrent Git operations needed explicit-path commits and retries

A shared main checkout can have another lane’s paths staged or its push in flight. A plain commit after explicit staging can still include pre-existing staged work.

## What happened

The distinct 2026-10-10 kernel push failure is recorded in
[submodule upstream refs](submodule-upstream-ref.md).

On 2026-10-10 this lane first observed foreign staged archive paths and `.git/index.lock` while preparing its initial lessons. It waited and committed only its own explicit pathspec in [6e50a83f](https://github.com/eunomia-bpf/ebpfos/commit/6e50a83f). Later push attempts around [e6a07e02](https://github.com/eunomia-bpf/ebpfos/commit/e6a07e02) and [1bfa285e](https://github.com/eunomia-bpf/ebpfos/commit/1bfa285e) returned remote “cannot lock ref … expected …” races; normal push retry succeeded/was up to date. No foreign files were reset, stashed or committed by these steps.

On 2026-10-10, publication of [the fault-store report cleanup](https://github.com/eunomia-bpf/ebpfos/commit/6b35858e) failed twice with `remote unpack failed: index-pack failed`. GitHub reported a missing temporary `objects/ghq_.../pack/pack-...pack` file while writing/renaming the received pack. This differs from a main-ref lock race; the server-side cause is unestablished. Another normal shared-lane push subsequently published the commit: `git merge-base --is-ancestor 6b35858e origin/main` succeeded. No force push, local rollback, credential change or raw-audit deletion was used. A failed individual push does not establish whether a later shared push has published its commit; check the remote-tracking ancestry before declaring publication still blocked.

An earlier dependency race occurred on 2026-09-20: [17befd35](https://github.com/eunomia-bpf/ebpfos/commit/17befd35) reverted five tests committed against another lane’s uncommitted traversal detector. The shared working checkout passed locally while a clean main lacked the function and raised AttributeError. The revert preserved the other lane’s uncommitted implementation. A verified commit must contain its actual test dependencies; seeing them in the shared worktree is not enough. This lesson applies independently of today’s index-lock/push races.

## Root cause

The index and remote main ref are shared mutable state. Inference: rechecking status alone does not prevent a race after inspection; committing an explicit pathspec limits which staged changes enter the commit.

## Options and trade-offs

Serializing all lanes would reduce races but waste authorized parallel work. Branches/worktrees would isolate indexes but are expressly forbidden here. Explicit-path commits with lock/push retry preserve shared work at modest coordination effort and no Linux/verifier/runtime effect. A genuine divergent remote would require investigation rather than force push; that did not occur in the cited retries.

## Decision and rule location

[AGENTS.md Git workflow](../../AGENTS.md) owns main-only, explicit staging, lock waiting and commit/push requirements. This lesson adds no new rule.

## Notice it early

Recheck status and staged paths immediately before the commit. Retry actual locks; never remove another process’s lock or force a remote update.

## Related lessons

[transitional removal](transitional-removal.md), [duplicate image batches](duplicate-image-batches.md), [archive relocation](archive-relocation.md).
