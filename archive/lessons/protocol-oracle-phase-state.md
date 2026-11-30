# An oracle required initial values after the protocol had advanced

A valid staged or retained protocol state can be mistaken for corruption when a test assumes every auxiliary field is still zero or every local operation starts the global sequence.

## What happened

The [2026-08-17 signed recovery review](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/signed-file-recovery-20260817/result-review.md) records assertions corrected for E4 staged while E3 is consumed, and for acquire IDs already consumed by admission. The [08-21 restore-rollback result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-restore-rollback-result.md), `701ae539`, preserves two failed preflights: dormant validation required retained audit witnesses to be zero although before/after both legitimately held transaction/provider 3/5. Equality fixed the oracle. Raw `results/split-restore-rollback-preflight-20260821a/`, its b/c reruns and `results/split-restore-rollback-committed-20260821a/`.

On 2026-10-10 commit `e58da3b6380d895ec7fb5359f79d8d221689338f` recorded the same trap in the [native robust-futex pending control](../../experiments/proto/archive/process-versions/robust-futex-pending/analysis.md). Its first run required a resumed old-address read to equal the word after the owner was reaped. It failed after 27 complete cases; the failing value was not printed. Corrected linked/stale cases observed four held-value reads and two death-value reads, while all six final old words were dead. The inspected exit path can wake the replacement waiter before later pending cleanup updates old storage; this mechanism explains the two observation phases without claiming a traced cleanup-call order. Raw failed/corrected runs remain in `results/px1-robust-futex-pending-20261010{a,b}/`.

## Root cause

The observer validated an imagined initial phase rather than the operation’s actual pre/postcondition.

## Options and trade-offs

Hardcoded zeros and first IDs are cheap but reject valid Linux/runtime progress. Capturing pre-state and checking the specific transition costs instrumentation and distinguishes retention from mutation. Merely ignoring fields can miss real state loss. These are bounded protocol observations, separate from stock memory safety and performance; current replacement must preserve real completed state.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md), [design P4/P5/Measurement](../../docs/design.md). The historical assertions were corrected; compiled replacement remains open.

## Notice it early

Document which fields change, persist or are staged at the tested phase. Include prior successful operations before the action under test.

## Related lessons

[Pending robust operations](robust-futex-exit-state.md#px1-robust-futex-pending-state), [effect registrations](effect-ledger-retirement.md), [test-run scope](test-run-not-execution.md).

## Closed admission precedes the completed-input check, 2026-10-13

The [complete-entry input test](../archive/experiments/rt-component-runtime/entry-set-arrivals-analysis.md)
first ran 152 accepted/completed operations and 304 original allocator calls in
native KVM, then reported eight errors because duplicate entry of each completed
held operation expected `EALREADY` while admission was closed. The existing
bound-entry protocol returns `EAGAIN` at the closed gate before inspecting the
operation record. Native controller exit 12 triggered producer cleanup (143);
no compiled guest ran. Raw: `results/rt-entry-set-arrivals-20261013-01/`.

The repaired diagnostic checks the actual admission phase and compares the
whole completed record and execution segment across refusal. The separate
native/eBPF pair then matches all 152 operations, 304 calls and 696 complete
arrival states; both source BPF objects and the manager instruction sections match the failed
attempt; the manager BTF/debug strings name its per-run generated C path. The preceding layout differential also passes. This repairs an
error-precedence expectation, not a runtime/verifier rule; checking refusal and
unchanged ownership retains the safety property instead of requiring a later
record-specific errno before an earlier gate. Raw repaired/regression runs are
`results/rt-entry-set-arrivals-20261013-02/` and
`results/rt-entry-set-arrivals-regression-20261013-01/`.

## Invalid transition does not advance a runtime writer, 2026-10-13

The [loaded-runtime handover](../archive/experiments/rt-component-runtime/entry-set-runtime-analysis.md)
first tries saved-return→empty with a stale token to invalidate a completed
scan. That transition is unsupported: saved source work must resume before it
can finish. The runtime returns `EINVAL` before claiming the inventory writer,
so the zero scan remains fresh and publication correctly succeeds. Eight such
assertions and their two dependent expectations produce 24 native diagnostic
failures despite nine runtime loads/closes and 152 completed source inputs.
Cleanup then terminates the producer; no compiled guest ran. Raw:
`results/rt-entry-set-runtime-20261013-02/`.

The corrected control uses the legal saved-return→executing transition with
the stale token. It returns `ESTALE` under the writer, preserving the slot and
advancing the generation, after which the expired-zero publication refuses.
A fresh scan permits publication. This repairs a diagnostic precondition, not
a runtime/verifier rule; an error returned before writer acquisition cannot
be used as evidence that inventory changed.
