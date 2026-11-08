# Per-root source fallback for denied native imports (2026-10-04)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The exact-image generated kfunc set remains bounded by the kernel's existing
256-ID syscall hook capacity. In the preceding selected cut, 105 first
failures were denied native calls. The generated report classifies 45 of
their signatures as unsupported returns, 38 as mutable pointers needing
an effect contract, 17 as pointer returns needing lifetime metadata, four
as foreign pointers, and one missing from that split manifest. None was a
first-failure BTF ID or program-type mismatch; none could be made safe by
raising a limit. The matching BTF has pointer tags but no declaration tags
for ownership. Registering void functions merely from their prototype
would expose context-sensitive functions such as `__schedule` and `do_exit`
without their preconditions, so that rule was not landed.

The cut splitter now accepts a per-root `id, callee` table for the existing
source-body fallback. `denied_frontier.py` generates exact symbol targets
from each root's guest denial and the pinned linked-IR inventory; a later
round retains that root's earlier targets while adding its newly exposed
import. The source body is compiled into the caller, and the stock verifier
checks the combined program. `select_provider.py` keeps the previous
object unless the retry is admitted or newly compiles. No verifier rule,
registration limit, or kernel source changed.

| Pinned 1,031-function cut | Retry roots | Retry BPF | Retry admitted | Selected BPF | Selected admitted | Native permission | Exclusive map | KOperation |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Prior | - | - | - | 872 | 205 | 105 | 0 | 0 |
| First feedback round | 105 | 58 | 12 | 872 | 217 | 93 | 0 | 0 |

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-denied-targets-20261004/`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#denied-targets).
