# The verifier driver exhausted its budget before a small root

A generated measurement entry can consume the stock verifier's control-flow budget before the named source body is checked. Reporting that interruption as rejection of the small source function assigns the failure to the wrong code.

## What happened

The completed WK `20261009T212020Z` report retained one own-admission loss, `bpf_prog_ksym_find`, with a 15-instruction compiled body. Its driver reached the stock 8,193-jump limit before that body, so the function was unmeasured and no closure loss was reported. The 2026-10-10 [76df28b5 correction](https://github.com/eunomia-bpf/ebpfos/commit/76df28b5) identified the unmeasured loss; [retained WK rounds](../history/2026-10-10-wk-whole-kernel-rounds.md) and `results/wk-20261009T212020Z/summary.json.gz` preserve the scope. [WK's report at 71eb9723](https://github.com/eunomia-bpf/ebpfos/blob/71eb9723/experiments/wk-whole-kernel/STATUS.md) still carries it. Test entries were never executed; this lessons lane did not rerun verification.

## Root cause

The retained report attributes the budget failure to the driver before the named global's check. Inference: source-body size alone could not describe the load's proof cost because the required entry also had reachable control flow.

## Options and trade-offs

A uniform richer driver can expose real unknown inputs but adds verification work. A thinner faithful entry may reduce that overhead, at compiler/harness effort and with a separate argument that it still checks the same input contract. Specializing inputs, deleting source behavior, raising budgets or counting a different global's success would change the question or violate the stock-safety invariant. Reporting the root as unmeasured is immediate and honest; it supplies no new admission or runtime performance result. These choices fit [Design P3/P4/P9 and Measurement](../../docs/design.md).

## Decision and rule location

WK records the named body as unmeasured pending a faithful check. [Design Measurement](../../docs/design.md) owns own-body attribution; [AGENTS.md](../../AGENTS.md) forbids raised budgets or structure-hiding repairs. A general driver improvement remains open.

## Notice it early

Locate the active verifier function and instruction when a budget fails. Compare driver and root sizes separately, and require the actual named success before assigning admission to the root.

## Related lessons

[Global verification attribution](global-verification-attribution.md), [missing load-group bodies](missing-load-group-bodies.md), [source-less admissions](source-less-admissions.md), [log capacity](px2-verifier-log-capacity.md).
