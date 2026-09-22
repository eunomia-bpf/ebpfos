# eBPFOS BusyBox delivery error retrospective

Date: 2026-09-22  
Decision: negative delivery verdict

## Decision and scope

The BusyBox milestone was not delivered. Current acceptance is **P2 KUnit 38/38,
BusyBox 0/5**. The five BusyBox workload outputs are guest `echo`, guest
`cat /hello`, guest shell `echo` plus `cat`, guest pipeline, and successor init.
None has a complete raw guest success oracle on the successor path. The original
`make kvm-test` oracle is also unmet. This report covers the compiler,
provenance, verifier, package, dispatcher, KVM harness, coordination, and review
choices that led to that result. It does not retract useful substrate; it rejects
claims that substrate constituted BusyBox delivery.

The P2 kernel continuation change `4136bd83a` and parent submodule-pointer commit
`41839a6` are useful, generic substrate. They authenticate a private continuation
chain, pin one epoch, enforce typed scalar transport, and exercise it with 38
KUnit cases. They are **not BusyBox acceptance**: no real `copy_strings` package
uses that ABI and no BusyBox workload token was produced by it.

## Source coverage and validity gates

The evidence hierarchy was often applied too late. The correct hierarchy is:

1. LLVM/source evidence must prove component identity, pointer provenance,
   bounds, mutability, effects, early exits, and ownership transfer.
2. Each generated entrypoint plus its reachable BPF-to-BPF helper closure must
   pass the upstream verifier independently and bind exact emitted bytes.
3. Every package member must be prepared before one atomic publication/epoch
   switch; admission failure must retain the old epoch.
4. A real four-vCPU guest must emit the workload oracle and propagate its true
   exit status.
5. Only the original `make kvm-test` closes the repository acceptance gate.

The 1,375-function single `program.bpf.bin` / one `BPF_PROG_LOAD` mega-program
is rejected as the final architecture. The repository already labels it as
stress evidence: it packs 1,375 component subprograms into 137,569 instructions
([`docs/component-model.md`](../docs/component-model.md#the-1375-function-aggregate-image-is-stress-evidence-not-the-runtime)).
It was valuable for exposing verifier defects, but its load verdict cannot be
the publication or runtime boundary.

The authentic failure at
[`results/jit-publish-typed-write-priority-65ff-8g-kvm-20260920/stdout.txt`](../results/jit-publish-typed-write-priority-65ff-8g-kvm-20260920/stdout.txt)
is decisive: **1,000,001 processed instructions, total_states=56,971,
peak_states=167,788**. That is failure evidence, not near-completion. There was
no JIT artifact, placement, BusyBox execution, or acceptable basis for a
percentage-complete claim; the companion
[`diagnosis.txt`](../results/jit-publish-typed-write-priority-65ff-8g-kvm-20260920/diagnosis.txt)
records `errno=28` and the absence of a BusyBox result.

Green process, PID, scheduler, manifest, publication, model, or KUnit status is
not BusyBox delivery. Those signals show that a prerequisite or control plane
step ran. They do not prove that an unmodified guest application executed the
successor implementation and produced the required bytes.

## Workload strata

Acceptance must advance in observable strata, never by infrastructure proxy:

| Stratum | Required raw guest evidence | Current result |
|---|---|---|
| 1 | BusyBox `echo EBPFOS` output and true exit status | fail, 0/1 |
| 2 | BusyBox `cat /hello` exact bytes and true exit status | fail, 0/1 |
| 3 | BusyBox `sh -c 'echo EBPFOS; cat /hello'` exact ordered output and true exit status | fail, 0/1 |
| 4 | BusyBox pipeline output, consumer result, and true pipeline exit status | fail, 0/1 |
| 5 | successor BusyBox init output and true exit propagation | fail, 0/1 |
| Repository gate | original `make kvm-test` | fail |

The post-publication runs are explicit negatives. For example,
[`results/selfhost-successor-busybox-echo-kvm-76c-x1/diagnosis.txt`](../results/selfhost-successor-busybox-echo-kvm-76c-x1/diagnosis.txt)
records successful root publication followed by `busybox_launch_state=0`, and
states that echo, cat, shell, pipeline, init, and `make kvm-test` did not
complete. The later
[`ee7-x5 diagnosis`](../results/selfhost-successor-busybox-echo-kvm-ee7-x5/diagnosis.txt)
again records `launch_state=0` and no workload oracle.

## Failure clusters, evidence, and denominators

### 1. The verifier boundary was wrong

- Denominator: one mega-program load containing 1,375 component identities.
- Result: 0/1 successful final-architecture loads; the verifier terminated at
  1,000,001 processed instructions with 56,971 total and 167,788 peak states.
- Evidence: the raw and diagnosis files above, plus the architecture correction
  in [`docs/component-model.md`](../docs/component-model.md#the-1375-function-aggregate-image-is-stress-evidence-not-the-runtime).
- Error: repeated local verifier-frontier repairs were treated as the shortest
  path even after the cumulative state space showed that one-FD aggregation was
  the wrong final boundary.

### 2. Generated calls did not necessarily execute Linux semantics

- Denominator: 7,112 decoded call relocations in the recorded bounded-memory
  artifact.
- Result: 6,149 were `bpf_ktime_get_ns` placeholders; 2,414 recorded no
  publication obligation.
- Evidence: [`docs/implementation.md`](../docs/implementation.md) records the
  counts and the split between compiler calls, component calls, indirect calls,
  and real pseudo-calls.
- Conclusion: placeholder `ktime_get_ns` or projection programs cannot prove
  executed semantics. A verifier-successful placeholder proves only that the
  placeholder was accepted.

### 3. Pointer authority followed scalarization instead of preceding it

- Denominator: the real `copy_strings` continuation evidence contains two loop
  boundaries.
- Result: 0/2 are decomposition candidates. Both remain
  `unresolved-live-resource`; the outer loop carries live page/mapping-related
  pointers and unresolved ordered effects.
- Evidence: [`.build/p1-continuation/provenance.json`](../.build/p1-continuation/provenance.json)
  and generator commit `81df0a0`.
- Error: pointer values were scalarized or projected before source authority,
  lifetime, bounds, mutability, and effects were carried end to end. Later
  commits such as `f4d656c`, `3e03618`, and `e587ad8` repaired important parts,
  but pointer authority was repaired too late, after the architecture had
  already accumulated scalar assumptions and verifier workarounds.

### 4. Harness success was confused with workload success

- Denominator: five required BusyBox workload outputs.
- Result: 0/5.
- The old `run-dispatch` KVM gate could pass after a reboot/QEMU exit without
  proving guest workload tokens. Commit `c8e7e92` corrected that class of error
  by requiring explicit protocol tokens because QEMU can exit zero after guest
  reboot either way. The earlier green result is therefore not retrospective
  workload evidence.
- Publication flags, manifests, prepared FDs, verifier admission, scheduler
  activity, PID liveness, model completion, and KUnit totals remain useful
  diagnostics, but none substitutes for raw guest bytes and exit propagation.

### 5. The package architecture arrived after too much mega-program work

- Denominator: one required real multi-entrypoint `copy_strings` package.
- Result: 0/1 implemented and executed.
- Positive substrate: commits `7b3a55f`, `93fb0d8`, and `c8e7e92` established
  exact per-entrypoint identities, multi-FD prepare, typed method routing, and
  atomic package publication.
- Missing vertical slice: the package serializer does not yet emit the P2
  continuation manifest, the generator does not yet emit the real four-provider
  `copy_strings` decomposition, and the harness has not executed it.

### 6. Coordination itself became a delivery blocker

Strict sole-writer rules and repeated review/status loops delayed the smallest
real vertical slice. They reduced edit collisions, but were applied as a global
serialization policy rather than narrowly around overlapping files. Reviews
repeatedly refined an ABI while the parent serializer, generator, package, and
harness slice remained absent.

Coordinator file-grant mistakes and oversized orchestration were delivery
failures. Ownership instructions changed repeatedly, sometimes reserving broad
paths when only a few files overlapped. Large orchestration prompts optimized
for preserving many concurrent lanes and statuses instead of completing the
next executable behavior. Green worker/model/process status was consequently
overweighted while the product denominator stayed 0/5.

## Alternatives and negative conclusions

Rejected alternatives:

- **One mega-FD:** rejected because cumulative verifier state dominates and one
  failure blocks the entire OS image.
- **One function per FD:** also rejected. It loses ordinary helper closure,
  creates excessive ABI boundaries, and cannot preserve local semantics merely
  by serializing every function call.
- **Deleted backedges, arbitrary bounds, constant substitution, projections, or
  helper placeholders:** rejected because they change termination, effects, or
  authority instead of proving them.
- **Raw pointer transport:** rejected because a pointer-sized scalar is not
  provenance, bounds, lifetime, or ownership.
- **Userspace runtime registry:** rejected because replayable handles move
  kernel authority into an unauthenticated lookup surface.
- **Native business fallback:** rejected because it would make the successor
  path donor-dependent and would not test the generated implementation.
- **More verifier limits:** rejected because the 1,000,001-instruction result is
  evidence that the compilation/publication boundary is wrong, not evidence
  that the limit is one increment too small.

The selected architecture is:

- independently verified entrypoint programs;
- internal BPF-to-BPF helper closures within each verifier unit;
- typed handle/capability call frames through the dispatcher;
- prepare every package member, then publish with one atomic epoch switch and
  retain the prior epoch for rollback.

It is neither one-function-per-FD nor one-mega-FD.

## Owner, action, and changed files

| Owner | Immediate action | Expected changed files |
|---|---|---|
| Provenance/generator | Produce source-authenticated mapping-free `copy_strings` boundaries, typed arguments, scalar bounds, effects, early exits, and independent verifier units | `tools/component-gen/ebpfos_pointer_provenance_pass.cpp`, `tools/component-gen/target_upstream_jit_request.py`, focused tests under `tests/llvm-guarded-pointer-integer/` and `tests/target-upstream-jit-request/` |
| Package/serializer | Extend the package schema and serialize the exact P2 continuation record at metadata key 1 from the same identities used for member loading and publication | `cmd/ebpfos-package.c`, `cmd/ebpfos-package.h`, package ABI tests |
| Loader/publication | Load all real entrypoint sections from one immutable snapshot, bind exact program images, populate/freeze both metadata records, and publish all FDs in one epoch | `cmd/ebpfos-elf.c`, `cmd/ebpfos-elf.h`, `tests/component-closure-entrypoints/` |
| Harness | Invoke the real typed `copy_strings` chain and preserve raw verifier, guest output, and exit status | `tests/component-closure-entrypoints/` and the existing BusyBox KVM harness |
| Kernel | No new work by default; accept a change only for a demonstrated generic substrate gap that cannot live in the parent | no expected files |

This table is a file-scope plan, not a grant to overwrite unrelated dirty work.

## Validation, uncertainty, and rollback trigger

Validation for the next slice is complete only when all of the following hold:

- LLVM sidecar rejects every boundary carrying an unresolved pointer, mapping,
  page reference, missing release, ambiguous effect, or omitted exit.
- Each real entrypoint and its exact helper closure independently passes the
  upstream verifier and binds its component, ABI, provenance, BTF, and emitted
  byte identities.
- Package preparation is all-or-nothing; a failure before publication leaves
  the old epoch visible and closes every new FD.
- The dispatcher accepts only the authenticated chain, typed handle/capability
  frame, scalar ranges, generation, and epoch.
- Raw guest output contains the five BusyBox workload oracles and true exit
  propagation, followed by an unchanged original `make kvm-test` pass.

The main uncertainty is whether the current P2 scalar-only frame is sufficient
for the real mapping-free `copy_strings` cut, or whether a distinct sealed,
kernel-private typed operation handle is required. The real P1 sidecar currently
says the observed loop backedges are unsafe cuts; it does not authorize guessing
an answer.

Rollback trigger: if the proposed vertical slice requires a raw pointer in the
caller-visible frame, leaves a page/mapping/reference live across providers,
needs the aggregate program to execute, substitutes a placeholder, or cannot
preserve every source errno and ordered effect, stop publication and retain the
last admitted epoch. Do not patch around the failure in the harness or verifier.

## Ranked candidate process and skill changes

1. **Make the workload oracle the planning denominator.** Every status must say
   `BusyBox n/5` and name the next missing raw guest token; infrastructure totals
   may be reported only as prerequisites.
2. **Require the smallest real vertical slice before breadth.** Complete one
   real `copy_strings` crossing through generator, package, dispatcher, guest,
   and exit propagation before adding more generalized roles or reviews.
3. **Put pointer authority before scalar lowering.** No pointer-shaped value may
   become a scalar/offset/handle until LLVM evidence proves identity, extent,
   mutability, lifetime, effects, and ownership.
4. **Scope sole-writer ownership to overlapping files, not whole subsystems.**
   Keep one writer per file while allowing non-overlapping serializer,
   generator, harness, and evidence work to advance concurrently.
5. **Cap review loops with an executable exit criterion.** A repeated ABI review
   must either find a concrete blocker or hand the slice back for execution; a
   green review is not a new milestone.
6. **Separate stress artifacts from production artifacts in names and gates.**
   The aggregate mega-program may benchmark the verifier but must never satisfy
   package or BusyBox acceptance.
7. **Treat coordinator mistakes as failed work.** Incorrect file grants,
   duplicated ownership, oversized orchestration, stale PID ownership, and
   status-only turns must be recorded as delivery defects, not neutral overhead.
8. **Keep one authoritative four-vCPU gate per completed slice.** Focused tests
   develop the slice; one raw guest run validates it. Do not multiply KVM runs
   that cannot emit the next missing workload token.

## Immediate next work

Implement the real `copy_strings` vertical slice in the parent userspace,
generator, package, and harness: independently verified entrypoint programs with
internal helper closures, typed dispatcher frames, exact continuation metadata,
and atomic package publication. Make it execute one real mapping-free crossing
and preserve Linux effects and error paths. Do **not** perform another kernel
rewrite unless that slice exposes a specific, source-backed blocker in the
existing P2 substrate.
