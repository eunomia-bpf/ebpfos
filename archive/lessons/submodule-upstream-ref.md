# The parent branch name was not the kernel submodule's ref

A submodule has its own checked-out ref and upstream. Passing the parent repository's branch name to its push can fail before publication, leaving the parent gitlink ready to reference a kernel commit that has not yet been published.

## What happened

On 2026-10-10 [9064e0f8](https://github.com/eunomia-bpf/ebpfos/commit/9064e0f8) records P initially pushing the pinned kernel with the parent's `main` name. Git returned `src refspec main does not match any`. The existing submodule branch was `ebpfos/v7.1.8`, tracking `origin/ebpfos/v7.1.8`. Reading those refs and pushing its configured upstream published kernel `c8da94d59` before the parent gitlink; no branch was created or switched. Evidence: `results/p-local-carry-20261010.tar.gz`, `compiler-identity.json` and `git-push-control.log`.

## Root cause

The push assumed the parent's branch existed in a separate repository. The reported source-ref failure concerns local ref selection, not credentials, compiler behavior or a rejected remote kernel change.

## Options and trade-offs

Creating or switching to a matching branch would add repository changes without answering the pinned-upstream workflow. Repeating the same push cannot create its missing source ref. Reading the actual submodule ref/upstream and publishing it first costs a small Git check and makes the parent reference fetchable. A detached submodule would require identifying the authorized destination rather than assuming one. These choices change no Linux behavior, verifier semantics or runtime performance; publication order protects the repository's reproducible compiler/L1 input.

## Decision and rule location

[AGENTS.md Git workflow](../../AGENTS.md) owns the pinned kernel and kernel-before-parent publication order. The observed ref was used without introducing a branch or another workflow policy. [Design KOperations](../../docs/design.md) owns the kernel change's meaning, separately from this push repair.

## Notice it early

Inspect the submodule's actual branch and upstream before pushing. Confirm the kernel commit is published before committing its parent gitlink, and distinguish a missing source ref from a lock/ref race.

## Related lessons

[Shared checkout commits](../../docs/dev/lessons/shared-checkout-commits.md), [changed vmlinux](changed-vmlinux.md), [unlocked carry contract](unlocked-bit-carry-contract.md).

## Cache-control publication recurrence, 2026-10-11

The same parent-ref assumption recurred for kernel `675d31bd1`. The missing
`main` push failed locally; the existing tracked `ebpfos/v7.1.8` ref then
published successfully before the parent gitlink. No ref was created or
switched. [Analysis/CSV](../../experiments/p-asm-files/BATCH.md) cite
`results/p-cache-control-20261011.tar.gz`: `kernel-push-missing-parent-ref.log`
and `kernel-push.log`. This repeats the established workflow trap and adds
no new compiler or execution result.

## Image preparation ancestry recurrence, 2026-10-11

The [WK image startup analysis/CSV](../history/wk-runs/wk-typed-store-image-e87ba7d05.md)
initially queried kernel `e87ba7d05` against the parent's `origin/main`.
That ancestry lookup failed locally with `Not a valid object name origin/main`;
the actual tracked `origin/ebpfos/v7.1.8` already contained the pinned commit,
and the corrected checked lookup succeeded. The host source archive build
had continued after the failed observer command; no kernel or parent gitlink
was mutated or published by it. Read the submodule's configured upstream,
and check a dependent command's return code rather than assuming the parent's
ref exists. Raw `results/wk-typed-store-image-e87ba7d05/kernel-ref-readback.json.gz`
retains both outcomes; no compiler/KVM admission or image completion is claimed
by this startup correction.

## Explicit-destination recurrence, 2026-10-11

U's `HEAD:main` push of kernel `a79e8e343` created an unintended remote ref
instead of failing locally. The configured pinned ref `ebpfos/v7.1.8` was then
published; the newly created ref was removed with an exact commit lease before
the parent gitlink. [Analysis/CSV](../archive/experiments/u-imports/percpu-logical-20261011.md)
cite `results/u-percpu-logical-20261011/final/additional/kernel-ref-correction.json.gz`.
An explicit destination can create a ref, so inspect the configured submodule
upstream before forming it; the parent's branch name still does not apply.
