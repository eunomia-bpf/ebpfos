# BusyBox locked-memory roots and caller preemption context

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

On the matching 990-function BusyBox set, this compiler change leaves BPF
codegen at **156/990** and increases stock-verifier admission from
**58/990 to 60/990**. No compiled or admitted function is lost.

| Paired arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Frozen compiler control | 156 | 58 |
| Locked-memory roots + caller context | 156 | 60 |
| Change | 0 | +2 |

The largest verifier rejection class was invalid memory access (67 roots).
The generic root selector previously recognized LLVM memory instructions
but missed required locked inline-assembly memory operands. It now uses
LLVM's indirect operand constraints to select the same checked diagnostic
map root. It contains no per-function cases and makes no additional bounds
claim; P lowers the operation and the stock verifier checks every access.

Unlock callees also consume a preemption depth supplied by their caller.
`u-entry-context`, enabled with `--entry-context`, composes the minimum and
net preemption effects of stock disable/enable kfunc calls through direct
callees and acyclic control flow. A uniform exit delta determines the
diagnostic wrapper's incoming depth and any balancing enables afterward.
Loops, recursion, unknown callbacks and unequal exit deltas are left
unchanged. This is compiler effect composition, not a verifier or a safety
proof. No kernel or verifier change was made.

| Function | Control failure | Candidate |
| --- | --- | --- |
| `_raw_spin_unlock` | Unmatched `bpf_preempt_enable` | Pass; 17 processed instructions |
| `_raw_read_unlock` | `R1 invalid mem access 'scalar'` | Pass; 19 processed instructions |

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-busybox-ipi-20261003/trace-final/executed-functions.tsv`, `results/s-busybox-entry-context-20261003/`, `results/p-current-20261003/full/`, `results/s-busybox-entry-context-20261003/paired.py`.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#entry-context-round).
