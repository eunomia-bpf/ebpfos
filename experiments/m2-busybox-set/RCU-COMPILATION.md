# RCU source selection: compiler-stage measurement — 2026-10-07

**Headline unchanged: 72/21,462 configured-image functions confirmed
closure-complete (0.3355%).** No new admission or paired case. The supplied
failed selections comprise **18 load-control contexts** and **one separate
RCU source-selection compiler attempt**. This is not a fresh measurement of
every unverified kernel function or the old broad rollout. This report retains
the first attempt; the [subsequent compiler review](USER-MEMORY-COMPILATION.md)
records section interpretation before MC, leaving seven unsupported sites.
The atomic metadata issue below is historical for that corrected retry;
neither attempt reaches load or KVM execution.

## What was actually attempted

V `6abf0bf1` selects original `bpf_rcu_read_lock`, `get_task_cred` and
`bpf_rcu_read_unlock` from canonical Linux `2d3e88d9f`. The selected graph has
three IR definitions, twelve assembly sites and source CPU-local
`__preempt_count` storage. LLVM18.1.3 source/BTF extraction succeeds; assembly
lowering aborts with return code **-6**, before BPF code generation. Stock
admission and KVM execution were not attempted. This counts as one composed
selection, not three rejected roots or eight independent compiler failures.

M2 independently rebuilds the archived C++ LLVM/libbpf extractor and replays
selection against the saved matching linked IR and raw BTF. Selected original
`closure.bc`, `source-closure.tsv` and `types.h` reproduce byte-for-byte.
Original producer commands and the replay's command-label normalization are
retained; no producer output is overwritten. This is a host source-projection
check, not a fresh lowering, load, execution or semantic proof.

## Retained compiler obligations

The actual unsupported diagnostics identify eight of twelve assembly sites:

| Cluster | Sites | Containing functions |
| --- | ---: | --- |
| GS-relative current-CPU preemption counter | 4 | `get_task_cred`, `bpf_rcu_read_lock`, `bpf_rcu_read_unlock` |
| Assembly scheduler-thunk call | 2 | `get_task_cred`, `bpf_rcu_read_unlock` |
| LOCK compare/exchange with `.smp_locks` metadata | 1 | `get_task_cred` |
| `ud2` trap | 1 | `get_task_cred` |

The first printed unsupported instruction is `get_task_cred`'s GS-relative
increment. The pass reports all eight sites before aborting; none is emitted
as BPF. Four empty compiler barriers lower. Counts classify actual compiler
diagnostics, not source text used to generate or rewrite code.

The original-source native diagnostic object has **two
`R_X86_64_PLT32 preempt_schedule_thunk` relocations**. The thunk is absent from
the C-level direct graph; its pinned source saves registers and calls
`preempt_schedule`. Thus three selected IR bodies do not establish a complete
machine-level closure. The diagnostic object is not a linked service and was
not executed as an oracle. These obligations also matter to the scheduler,
wait and quiescent-state runtime needed by the requested subsystem switch.

## What remains unproven

The real current-CPU storage contract, scheduler thunk/callee closure,
source atomic and trap semantics remain open. An expected private preemption
counter cannot justify dropping a source scheduler path. Likewise, an ordinary
compiled call named `bpf_rcu_read_lock` does not establish stock-verifier RCU
state: special native kfunc IDs control that analysis. A native wrapper or
name substitution would leave the end-state closure and lifetime obligations
open.

No admitted driver, owner-constructor closure, protected-pointer access,
escape/reclamation result or generally handled RCU idiom follows. There is
no verifier failure to cross-check for this attempt. The existing legacy
339/367 association and its limitations remain unchanged; compiler diagnostic
clusters are separate from those historical load messages.

[IDIOMS.md](IDIOMS.md) now includes these source-selection compiler failures
in a separate section. [Structured records](closure-compilation-attempts.json)
retain roots, stages, all unsupported sites, source projection checks and
hidden machine dependencies. Subsequent report regeneration retains the
section without adding its roots to admission or conditional idiom coverage.
The smallest-deficit ranking, milestone candidates and pipe recommendation
remain unchanged. Complete subsystem admissions / concurrent KVM switches
remain **0/0**, all-eBPF boot untested.

Producer raw: `results/v-rcu-read-side-closure-20261007.tar.gz`, SHA256
`82702fb0c9bfcb7cae931833fa9d91cd41861660b26f51aeacd2a137faf4c093`.
M2 raw: `results/m2-rcu-stage-review-20261007.tar.gz`, containing the producer's
actual commands/return codes/failures, original selected source/native
projection, replay commands/projection comparison and refreshed census.
Selected projection IR is cited here; large original IR/images stay canonical.
Own archive payloads are individually read back and hash-compared before
expanded output removal. Removed Python generators: **0/82**.
