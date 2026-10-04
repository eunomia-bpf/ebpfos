# Per-root source fallback for denied native imports (2026-10-04)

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
| Second feedback round, focused | 22 | 15 | 4 | 872 | 221 | — | — | — |
| Third feedback round, focused | 7 | 6 | 1 | 872 | 222 | — | — | — |
| Fourth feedback round, focused | 3 | 3 | 1 | 872 | 223 | — | — | — |
| Final full reload | — | — | — | **872** | **223** | **87** | **0** | **0** |

The first and final selected rounds each completed all nine four-vCPU KVM
batches with exit 0 and matching case markers. The intermediate selected
counts use focused four-vCPU KVM admission of changed objects; the final
row reloaded all 872 compiled objects. Each feedback round adds the denied
source callee to that root's earlier targets.
The fourth round's two remaining candidates stop at unsupported struct
return ABI and read-only pointer access, with no new denied native callee.
The final 223 admitted objects contain 1,077 static native dispatch sites,
versus 902 in the prior 205 admitted objects. These are sites, not observed
workload calls or runtime `D_L`. The final 649 rejected loads include 120
static-map linkage, 112 missing extern BTF, 108 invalid map FD, and 87 native
kfunc permission first barriers.

Raw compiler coverage, binding tables, full and focused guest logs:
`results/u-denied-targets-20261004/`. Guest kernel SHA-256 is
`c6bd1e7993ab1808310c0ecbf0e6808dc64b66d1489ab461e1a00e4508f39eb8`;
loader libbpf SHA-256 is
`a4b7a53989d2d236ba5f45fc6f44c77de1ae4f617d320b75712e380b5f37c092`.
The latest separate composed BusyBox route remains 23 substituted / 20
exercised; no composed rerun or runtime `D_L` measurement was made here.
Synthetic-entry admission is not live execution. Arena compatibility
provides isolation, not verification.
