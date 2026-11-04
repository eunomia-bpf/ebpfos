# The negative load oracle expected the wrong verifier errno

The [parameter-name prototype](../../experiments/proto/archive/loops/parameter-name-verified-steps/README.md)
repeats this on October 13: the uncut stock load returns `-E2BIG` (-7),
with `BPF program is too large. Processed 1000001 insn`. Both native/JIT
KVM guests pass, but the first extract expects `-EINVAL` (-22) for that
baseline and stops. The corrected report retains the actual return and raw
processing-limit cause; it changes no source/object and runs no new guest.
[Measurements](../../experiments/proto/archive/loops/parameter-name-verified-steps/measurements.csv)
retain the rejected baseline and both admitted forms. Compressed
`results/proto-parameq-20261013-01/initial-extraction{.py,.json}.gz` keeps the
failed expectation. Loop and processing-limit rejection codes need not agree;
use the actual pinned load path rather than a generic denial code.

A rejected program does not necessarily return EPERM. A negative load test must identify the intended rejected operation and its actual load-path error; otherwise it can reject its own correct verifier outcome or accept an unrelated setup failure. The [July 28 plan review](https://github.com/eunomia-bpf/ebpfos/blob/1f5d0c9d699163cd70284dd21a4da6dbf02803bc/docs/tmp/2026-07-28-agent-workspace-rq3-boundary-plan-review.md) found exactly that mismatch before execution.

## What happened

In round 2 on 2026-07-28, the review says the draft expected EPERM for both a write to the read-only context and a return outside the action range. The modified `namei_ext` implementation instead propagated EACCES and EINVAL, respectively. The corrected [whole plan](https://github.com/eunomia-bpf/ebpfos/blob/1f5d0c9d699163cd70284dd21a4da6dbf02803bc/docs/tmp/2026-07-28-agent-workspace-rq3-boundary-experiment-plan.md) requires EACCES with context-access evidence and EINVAL with an out-of-range R0. Round 3 returned PLAN GO; that verdict was permission to implement/test the plan, not a load result. Both final documents were committed in [1f5d0c9d](https://github.com/eunomia-bpf/ebpfos/commit/1f5d0c9d). The original erroneous draft is described by the review, not independently recovered here as an earlier committed plan.

The two whole [invalid-context](https://github.com/eunomia-bpf/ebpfos/blob/1f5d0c9d699163cd70284dd21a4da6dbf02803bc/bpf/policies/rq3_invalid_ctx_write.bpf.c) and [invalid-action](https://github.com/eunomia-bpf/ebpfos/blob/1f5d0c9d699163cd70284dd21a4da6dbf02803bc/bpf/policies/rq3_invalid_action.bpf.c) fixtures encode different faults. The first writes `ctx->event` and returns PASS. The second returns `BPF_NAMEI_EXT_SELECT_TARGET + 1`; the [ABI header](https://github.com/eunomia-bpf/ebpfos/blob/1f5d0c9d699163cd70284dd21a4da6dbf02803bc/bpf/include/namei_ext.h) defines SELECT_TARGET as 3, so this is constant action 4 outside `[0, 3]`. The two separate objects keep a rejection of one fault from hiding the other. These are tests of that retired custom program type, not universal stock-program return rules.

The whole 1,205-line [C runner](https://github.com/eunomia-bpf/ebpfos/blob/1f5d0c9d699163cd70284dd21a4da6dbf02803bc/experiments/agent_workspace_rq3/namei_ext_rq3_faults.c) shows how the corrected relation was implemented. `expect_rejected_load` allocates a zeroed 1 MiB kernel log at level 1, opens the object and loads it if opening succeeds. It converts libbpf's negative return to a positive reported errno, rather than reading an unrelated global errno for the load. It writes a separate raw verifier log and passes only if the load failed, the error equals the expected value and the required log fragments occur. Allocation or log-preservation failures emit failed cases. Main requires `invalid bpf_context access` for EACCES, and both `At program exit` and `[0, 3]` for EINVAL; a failing negative case stops before runtime fault execution.

The scoped [analyzer source](https://github.com/eunomia-bpf/ebpfos/blob/1f5d0c9d699163cd70284dd21a4da6dbf02803bc/analysis/agent_workspace_rq3/analyze.py), including complete `analyze_boot`, adds stronger checks for formal analysis: exactly one observed fault row per named case, errnos 13/22, required raw files, and the context `off=0 size=4` or constant `R0` range `smin=4 smax=4` diagnostics. The runner's substring check alone does not establish those finer facts; the analyzer's stricter contract does not prove it was invoked on every development root. These source distinctions avoid upgrading an authored matcher into a newly executed negative control.

The [fault implementation report](https://github.com/eunomia-bpf/ebpfos/blob/1f5d0c9d699163cd70284dd21a4da6dbf02803bc/docs/tmp/2026-07-28-namei-ext-rq3-fault-matrix-implementation.md) reports the two actual rejection outcomes and diagnostics under `results/experiments/agent-workspace-rq3-faults/20260728-rq3-faults-preflight2/`, with `invalid-ctx-verifier.log`, `invalid-action-verifier.log`, observations and guest identity files. It separately reports integrated preflight7's 19 runtime oracles and 18 policy lifecycles; the extra warm/cold target-zero observation shares a lifecycle, so those counts are not interchangeable. The [accounting/oracle repair report](https://github.com/eunomia-bpf/ebpfos/blob/1f5d0c9d699163cd70284dd21a4da6dbf02803bc/docs/tmp/2026-07-28-agent-workspace-rq3-oracle-accounting-repair.md) later reports exact verifier evidence in preflight14 at `results/experiments/agent-workspace-rq3/20260728-rq3-full-preflight14/`, while leaving the clean-commit formal boots as future work. No original raw verifier log was independently recovered or reexecuted in this follow-up. The July kernel gitlink 1e81d4793c78b7667d0798248c70c0b15a2c3877 is unavailable in the current object store; the report supplies the historical result, not a fresh kernel-source verification.

## Root cause

The draft used a generic denial expectation instead of the actual program type's load contract, as identified by the [review](https://github.com/eunomia-bpf/ebpfos/blob/1f5d0c9d699163cd70284dd21a4da6dbf02803bc/docs/tmp/2026-07-28-agent-workspace-rq3-boundary-plan-review.md). Inference: errno alone cannot locate a failure stage, because object opening, relocation, BTF loading and program verification can each fail. The source's required diagnostic prevents an ordinary empty-log open failure from satisfying the declared negative relation. Matching the actual failure protects the test's meaning; it does not weaken the verifier or establish all malformed programs are contained.

## Options and trade-offs

- Require the actual API error and operation-specific verifier evidence. This was the recorded repair. Separate fixtures/raw logs cost small orchestration effort and retain the intended rejection without changing source semantics, verifier checks or budgets. A source-justified valid counterpart can separately establish that the load setup works; no new counterpart test is claimed here.
- Accept any failure. This is easy but lets unsupported program types, missing objects or other setup failures masquerade as the intended context/action rejection. The [runner's combined relation](https://github.com/eunomia-bpf/ebpfos/blob/1f5d0c9d699163cd70284dd21a4da6dbf02803bc/experiments/agent_workspace_rq3/namei_ext_rq3_faults.c) instead keeps those cases failed.
- Match exact diagnostic text. The historical formal analyzer did this for the pinned build, which exposes precise offsets and scalar ranges. It is brittle across compiler/kernel diagnostic changes; a current control must preserve the raw new failure and check the same semantic reason, rather than inventing success or forcing an old sentence. No parsing-cost or load-time improvement was measured.

Today's [design Verification, P3/P4 and Measurement](../../docs/design.md) requires faithful automatically compiled Linux and real stock admission with unchanged limits, with the single authorized typed-store rule. The [historical design](https://github.com/eunomia-bpf/ebpfos/blob/1f5d0c9d699163cd70284dd21a4da6dbf02803bc/docs/design.md) still used a native VFS extension and custom action ABI. Porting its fixture without that interface would test a different failure; neither its EINVAL action rejection nor its plan GO establishes present compiled-closure admission. Unrelated ownership-comparison detail stays in the [workload summary](historical-workload-oracles.md).

## Decision and rule location

The historical plan and fixtures adopted the actual EACCES/EINVAL relation, with preflight evidence reported separately. [AGENTS.md Safety invariant and Execution evidence](../../AGENTS.md) owns real verifier identities and raw failures; [design Verification](../../docs/design.md) owns current admission. These codes remain scoped to the named old type/kernel, and today's source-faithful stock closure remains open. No new provenance registry or product gate is added.

## Notice it early

Before declaring a negative expected result, load the minimal fault through the actual API, preserve its return and raw diagnostic, and identify whether execution reached the intended verifier check. Keep API negative returns distinct from syscall `-1`/errno and target exit status. Review plans against those observations before larger matrices, as the [July review](https://github.com/eunomia-bpf/ebpfos/blob/1f5d0c9d699163cd70284dd21a4da6dbf02803bc/docs/tmp/2026-07-28-agent-workspace-rq3-boundary-plan-review.md) required. This documentation audit ran no compiler, host-load or KVM test.

## Related lessons

[VFS callback return conventions](vfs-hash-negative-error-convention.md), [negative helper returns](negative-return-versus-errno.md), [verifier log capacity](px2-verifier-log-capacity.md), [target-zero walk modes](zero-target-error-walk-mode.md).
