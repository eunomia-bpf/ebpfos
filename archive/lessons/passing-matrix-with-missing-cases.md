# A passing matrix could omit planned cases

A runner can report that all emitted cases passed while never emitting important cases from the intended workload. Checking only failures makes an incomplete matrix look complete.

## What happened

On 2026-09-19 the [September 19 fixture/path correction](https://github.com/eunomia-bpf/ebpfos/commit/e7ff380e96a3f77265512a9338c308eb6ebbb813) found that the declared successor set contained `busybox cat /hello` and shell echo/cat, but omitted the exact headline milestone `/bin/busybox echo EBPFOS`. It added `busybox-echo` with exact stdout and exit zero as the first declared workload. The full body reports five accepted fixture oracles; the [whole archive test](https://github.com/eunomia-bpf/ebpfos/blob/f81a91497bc84d11a0e6ca48c6bc8f6aac1e2db1/tests/target-immutable-ramfs/test_target_immutable_ramfs.py) executes those commands in host chroot, while monitor acceptance is fixture validation. No raw KVM result is named for this addition. A shell printing the same text was not execution of the separately named direct command.

The July 13 [matrix repair](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-13-agent-workspace-matrix-completion-gates.md) found the experiment target could pass without planned lower-filesystem controls, final manifests, metrics or invalid-target cases. July 14 [follow-up](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-14-agent-workspace-matrix-rq2-hard-gates.md) added missing source-like `.git`/`src` and parent-directory coherence rows after inspecting the first new raw run. The corrected `results/experiments/agent-workspace-matrix/20260714T225035Z-deaf17c0/` supplied those cases, but source-workload review remained pending. These checks protected observed missing semantic cases, not arbitrary identities or document hashes.

The earlier [June 15 performance comparison review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-eval-osdi-performance-comparison-verdict.md) found baseline qualification deriving its required benchmarks from names already observed. An omitted benchmark could therefore disappear from the requirement. The repair used the eight actual external operations and retained missing-case fields; the expected-set smoke `results/eval-osdi/baselines/20260615T-kvm-external-baselines-expected-set-smoke-v1/` passed all five baselines while correctly remaining below the repetition budget. The record identifies the defective predicate, not an executed omitted-case negative control.

The August 7 [Bazel re-entry result](https://github.com/eunomia-bpf/ebpfos/blob/14cc170c/docs/tmp/2026-08-07-build-action-rq2-reentry-preflight-result.md) provides an executed counterexample to completeness: both real arms passed all Make gates and matching 65-line outputs, but unknown.txt created after setup was tested only by lookup. Enumeration rejected undeclared-* names and never unknown.txt; the unknown_hidden boolean overstated the executed directory oracle. Raw: results/experiments/build-action-rq2-preflight/20260808T102201Z-w3-rq2-reentry-preflight01/. The completed mechanical status was retained, but review withheld successful-preflight/formal/performance claims. Aggregate readdir activity cannot identify the missing filename check.

The August 1 [portal implementation review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-08-01-rq2-official-xdg-portal-implementation-review.md) also found same-length duplicate samples could satisfy row counts. Analysis required exact sample IDs 0..N-1 and exact five-state identities, with a same-length duplicate-ID negative check. The July 29 [toolchain formal review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-toolchain-environment-formal-result-review.md) found the finalizer omitted requirements for seven lifecycle and five counter records per boot, but independently verified all were actually present in its three formal boots. Repairing future completeness checks did not require discarding that fully observed result. Counts alone cannot establish membership or uniqueness.

The [August 8 batching plan review](https://github.com/eunomia-bpf/ebpfos/blob/1d2af5c/docs/tmp/2026-08-08-kubernetes-configmap-setup-batching-plan.md) rejected a one-element-only functional check because it omitted multi-entry and partial-failure behavior. The [actual batch control](https://github.com/eunomia-bpf/ebpfos/blob/f899d583/docs/tmp/2026-08-08-target-registration-batch-functional.md) then observed a successful first registration followed by a missing-path failure, checked ID 1 visible before clear and all four IDs absent after clear, and tested full registration and ID reuse. Modified-kernel `results/phase1/20260808T140941Z-target-batch-functional` passed 150 functional rows and separate AB/BA diagnostic rows. A rejected pre-first-write attempt would not exercise rollback of a real prefix; the corrected checks established that specific prefix, without proving arbitrary batch/concurrency correctness.

## Root cause

The success predicate covered observed failures without covering required semantic observations. The reports directly identify the missing-case gap; inference: the target’s matrix name encouraged a broader completion reading than its emitted cases supported.

## Options and trade-offs

Adding the exact declared echo operation costs a small fixture and an additional actual run when the compiled closure becomes available. Reusing shell echo output is cheaper but substitutes another entry path and can omit dependencies of the requested command. Host archive execution checks packaging and expected bytes/status; it cannot supply stock admission or compiled-kernel performance. [September 19 fixture/path correction](https://github.com/eunomia-bpf/ebpfos/commit/e7ff380e96a3f77265512a9338c308eb6ebbb813), [Design Measurement](../../docs/design.md).

Checking the actual required operations and terminal outcomes is inexpensive and catches this observed omission. A global list of unrelated signatures or provenance identities adds effort without establishing semantics. Narrowing the claim to the cases actually emitted is honest, but leaves the full experiment unfinished. Today complete source closures and Linux oracles remain separate from stock BPF admission; an empty or partial successful matrix establishes no omitted behavior or its performance.

## Decision and rule location

Historical semantic-case coverage was repaired, with independent source-oracle limits retained. [AGENTS.md Execution evidence](../../AGENTS.md) owns checks for real observed bugs; [design Measurement and What is proven](../../docs/design.md) own completion scope.

## Notice it early

Compare the operator's exact executable/arguments with the declared set before counting passing rows. Keep host command execution, monitor fixture acceptance and actual guest execution distinct. The September missing echo case is established by the [before/after fixture](https://github.com/eunomia-bpf/ebpfos/commit/e7ff380e96a3f77265512a9338c308eb6ebbb813), without an invented guest success.

Compare the intended operations with emitted results, not just the number of failures. A missing required semantic outcome needs an incomplete verdict even when every available row passes.
