# Return a pending accepted input to waiting

The allocator runtime now returns an accepted input and its pending execution
reservation together, before source entry. Separate native and compiled KVM
guests reproduce the old stranded input and verify the repaired operation.
The primary pair completes 168 inputs/336 original Linux calls, including eight
pairs of concurrent dispatchers returning the same pending input. Executing and
completed inputs refuse deferral. Live BusyBox caller binding remains open.

## Why this operation is needed

The chosen component remains Linux `pcpu_block_update`, admitted with closure
in WK's per-function table and observed on BusyBox allocation paths. Its two
loaded entries operate on four supplied CPU-local records. The existing tests
already load, switch, migrate the 32/40-byte layout, reverse registration effects
and replace the manager. The preceding bound-completion step finishes an input
only after its source entry returns. It cannot return pending work to waiting.

`results/rt-pending-defer-unsafe-20261013-01/` releases a pending execution
reservation through the existing unbound execution primitive. That succeeds,
but leaves the input claimed. Retrying its original acceptance returns `-EBUSY`
with a free execution slot. Both guests retain the original input bytes and
execute zero source calls. This is a failed handback protocol, not a verifier
failure or source algorithm mismatch. The diagnostic publishes no replacement
and intentionally exits controller 12/workload cleanup 143.

## Product C and ownership

`ebpfos_arrival_defer_bound` acquires the inventory writer used by claims and
publication. It checks the input claimant and execution ticket, claimed input,
pending holder and live version/kind before writing either record. It retains
the acceptance, operation and both scalar arguments; changes the input to
waiting with no claimant; and clears execution holder/version, retaining the
reservation ticket and kind. A new claim gets a fresh inventory ticket.

Failed requests preserve both records. A refusal that acquires the writer can
advance its sequence. A duplicate handback returns `-ESTALE`; there is no claim
remaining for the old owner. An old pending-to-executing transition returns
`-EBUSY` while the slot is free and `-ESTALE` after a new reservation. Executing
or saved holders refuse deferral, even after a source effect has completed.
A completed input also refuses. These restrictions prevent this operation from
being used to restart already executed source work.

The entry owner marks its segment executing before calling source code. It
supplies stable input/slot association, disjoint storage and allocation lifetime,
and relinquishes the input after successful handback. This operation does not
discover source frames, cancel a Linux syscall, recover a dead owner, discard an
accepted operation or transfer a partially executed continuation. It is one
writer interval, not an atomic multiword snapshot for unsynchronized readers.
The source function, public record layouts, kernel, native set and verifier
remain unchanged; no new KOperation or field-authority annotation is added.

## KVM execution

Primary: `results/rt-pending-defer-20261013-01/`. Native Linux runs separately
from the compiled guest. Both controller/workload exits are zero. Each of eight
pre-entry handbacks retains full input values. Two dispatchers run on distinct
CPUs, retry writer contention and retain private replies: exactly one succeeds
and the other returns `-ESTALE`. Both source calls later run through the fresh
claim, with no source work executed by handback itself.

| Primary observation per guest | Count |
|---|---:|
| Pending inputs returned / concurrent pairs | 8 / 8 |
| Executing / completed handback refusals | 168 / 168 |
| Stale deferred-owner entry refusals | 8 |
| Inputs completed / original Linux calls | 168 / 336 |
| Concurrent claim / completion / producer pairs | 8 / 8 / 8 |
| Crossed execution-ticket refusals | 16 |
| Pending completion refusals | 176 |
| Source loads / closes / second-entry load failures | 26 / 26 / 8 |
| Layout publications / cancellation trials / inverse refusals | 9 / 8 / 4 |
| Residual registration targets / unexpected failures | 0 / 0 |

All 23 differential streams match, twenty-one byte-for-byte and two using the
existing limited producer acceptance-ticket projection. Full unprojected input
and operation histories remain committed. Handback input/slot bytes and both
actual dispatcher replies are checked without projection. Every returned input
later has exactly one completed source operation under a newer claim and the
same acceptance.

Regression: `results/rt-pending-defer-runtime-20261013-01/` actually replaces
the compiled allocator manager while using the new operation. Its additional
control closes admission with a pending input, observes that holder block drain,
returns the input to waiting and observes a complete zero-holder scan. The input
still cannot enter the closed graph. Reopening the unchanged graph retains its
complete bytes; a fresh claim then executes it. All eight trials run in each
guest, alongside the existing held-manager and saved-continuation tests.

Both guests complete 160 inputs/320 original calls, nine actual manager
loads/closes and eight replacements, with four held manager calls and four
saved successful continuations. All 22 differential streams match byte-for-byte.
Each guest also preserves eight mismatched completion pairs, refuses 168 pending
completions, 160 executing handbacks and 160 completed handbacks. Unexpected
failures and residual registration targets are zero.

The extracts retain 1,440 full handback records across the four successful
guests, including every successful return and every refusal, plus 656 full
completion records. Thirty-six baseline comparisons preserve Linux outputs,
CPU effects, operation counts, registration counts and migration outcomes
against the two preceding bound-completion runs. The arrival-verdict byte
stream changes because reclaims add actual duplicate/stale request checks; its
accepted/completed counts and zero failures are checked directly. Writer tickets
and old transaction histories change. No equality with those old opaque values
is claimed; the new full histories are compared against the separate native
oracle.

## Admission, workload and timings

All guests use retained L1 Linux 7.1.8 #6 SMP PREEMPT, four CPUs and 1 GiB,
Clang/LLD 18.1.3, image SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
Runtime C is lowered by the retained project LLVM pipeline. The C++ boundary
uses libbpf's C API for bootstrap, transport and observation. Image, canonical
IR/BTF and library are read in place; this workstream runs no whole-image batch.

The primary compiled manager processes **10,759 instructions**; replacement
manager variants process **11,746/11,747**, and the unchanged independent owner
**1,404**, all under limit 1,000,000. The 156 retained admission rows also show
every original source body checked in each successful load. Original provider
and full source component objects remain byte-identical; manager code changes
for the new transition. No source-function admission gain is claimed.

| Primary phase | Native median | Compiled median | Samples |
|---|---:|---:|---:|
| Layout publication | 1.105 us | 3.920 us | 8 |
| Closed interval through publication | 1.3516145 ms | 1.161536 ms | 8 |
| Ordinary accepted entry | 207.060 us | 294.3515 us | 128 |
| Regression manager publication | 1.360 us | 32.675 us | 8 |

These separate guests share a host. Ordinary-entry timing includes transport,
CPU pinning, input/reservation checks, observations, CSV writes and the added
refusal controls. It measures neither bare Linux-call cost nor zero switching
overhead. The original direct-call source objects remain byte-identical; there
is no new lookup or accounting in either source call. Concurrent handback is
counted, not separately timed; no cross-run speedup or overhead attribution.

Primary native/compiled traces record 8,703/10,430 kernel allocator calls,
including 5,081/6,488 BusyBox calls, with no recorded `LOST`. Those live Linux
workload calls are separate from the 336 private compiled-component calls.
WK's last completed BusyBox line remains 53/1,012 admitted with closure.
Original caller integration, all-context holder/reference discovery and source
callback/timer/work/ops registration idioms remain open; executed BusyBox
replacement share remains zero. This step adds a pre-entry runtime transition,
not another source-function admission or live kernel route.

Every raw run keeps compressed guest output, verifier logs, inputs and complete
build work under its cited `results/` directory. `pending-defer-*.csv` retains
verdicts, full record bytes, replies, original state, migrations, effect journal,
actual admission, timings, traces and baseline checks. Each CSV is below 1 MB.
The README gives reproduction commands. The existing paired-state lesson owns
this recurrence rather than a new rule or safety boundary.
