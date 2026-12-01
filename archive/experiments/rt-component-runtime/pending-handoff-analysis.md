# Carry pending input through allocator layout publication

The allocator's compiled runtime operations now have a complete differential
for returning an old pending input to waiting, carrying it through migration
failures and publication, and executing it once in the new graph. Separate
native and compiled KVM guests complete 168 inputs/336 original Linux calls.
The pending reservation alone refuses copying, publication and retirement;
a fresh claim in the replacement owns the eventual source operation.

This step integrates the existing product C operations. It adds no runtime,
kernel, compiler or verifier change. The test boundary is C++ with libbpf's C
API; Python orchestrates and extracts reports. Original Linux and runtime
code remain compiled by the retained project pipeline. Live BusyBox entry
binding remains open.

## Component and protocol

The target remains closure-admitted Linux `pcpu_block_update`, observed on
BusyBox allocation paths in WK's table. Two entries of one object share four
CPU-local owned records. The source's 32/40-byte type changes, all known users,
BTF-generated copies and two export registrations publish in one epoch.
The [preceding handback](pending-defer-analysis.md) returned pending inputs
and reopened the same graph. This measurement carries one across publication
of the other graph instead.

In every trial, two actual source entries retain old CPU-local pointers.
Another accepted input takes a pending reservation in that same old version.
Admission closes. Joining each actual call removes its executing reservation,
but the pending reservation still holds the old version. With it as the only
remaining holder, migration, publication and retirement each return `-EBUSY`.

The owner invokes compiled `ebpfos_arrival_defer_bound`. It returns that input
to waiting and releases the pending reservation together, preserving acceptance,
operation and scalar arguments. A complete scan now reports zero old holders.
The old reservation cannot enter, and the waiting input cannot enter the closed
graph. It stays unchanged through copy cancellation, an unsupported generated
inverse, repair, partial registration rollback, complete generated copying and
joint code/type publication.

A fresh claim reserves the new version. The old claimant cannot enter, defer or
complete that new reservation: all return `-ESTALE` and preserve both records.
All old descriptors close before the new claim executes the original algorithm.
It produces two calls entirely in the new graph and finishes its accepted input
once. The operation and acceptance stay unchanged; its claimant is newer.

This requires the entry owner to mark executing before source entry and keep
input/slot association, storage lifetime and typed argument meaning stable.
Returning partially executed source work or saved frames remains forbidden.
Known holders here are three supplied entry records; general CPU/task/device
frame discovery and caller closure are not established. Inactive copied storage
may retain candidate bytes on abort. The active post-drain data and accepted
input remain preserved; cancellation does not restore a stale source snapshot.

## Separate KVM execution

Primary: `results/rt-pending-handoff-20261013-01/`. Both controller and BusyBox
workload exits are zero. Ten complete checkpoints per trial retain the input,
its slot, all three slots, both full CPU-local storage arrays, binding, closure,
copy phase and completed source count. The snapshots show old holder counts
three, then one after both actual calls return, then zero after handback.
The existing concurrent observation stream also retains the intermediate
pending-plus-executing state after the first call returns.

| Observation per primary guest | Count |
|---|---:|
| Pending inputs transferred to the replacement | 8 |
| Pending-only migration / publication / retirement refusals | 8 / 8 / 8 |
| Released or stale old-owner entry/defer/completion refusals | 32 |
| Complete handoff checkpoints | 80 |
| Accepted inputs completed / original Linux calls | 168 / 336 |
| Concurrent claim / completion / producer / handback pairs | 8 / 8 / 8 / 8 |
| Crossed execution-ticket refusals | 16 |
| Pending completion refusals | 184 |
| Source loads / closes / rejected second entries | 26 / 26 / 8 |
| Layout publications / cancellations / inverse refusals | 9 / 8 / 4 |
| Residual registration targets / unexpected failures | 0 / 0 |

The eight claim races now reserve the old pending input before closure. Their
winners are retained until handback; no source operation executes under those
old claims. Later serial claims select the replacement. Eight completion races
finish those new claims once. This changes where claims occur, not their source
inputs or completed multiplicity. All 25 primary differential streams match:
twenty-two byte-for-byte, with only the preceding producer acceptance-ticket
projection on inputs, operations and handback records. Complete unprojected
histories remain. Twenty-four handback rows differ in that ticket across six
producer races; every ticket matches its own actual producer reply, stored
acceptance and completed operation. Claims, slots, arguments and source effects
are not projected. The initial extraction refusal and all differing rows remain
in the primary run's compressed `report-diagnostic.json.gz`. This extends the
existing comparison to another record containing the same opaque ticket; no
guest or runtime rerun is assigned to that report correction.

Fresh regression: `results/rt-pending-handoff-runtime-20261013-02/` runs the
same layout handoff while actually replacing the compiled manager. Both guests
complete 160 inputs/320 original calls, nine manager loads/closes, eight manager
replacements, four held manager calls and four saved successful continuations.
All 24 differential streams match byte-for-byte. Each guest retains eight
layout handoffs and refuses 24 pending-only updates and 32 old-owner requests.
The earlier closed-admission handback controls also pass. Both controller and
workload exits are zero, with no residual registration targets.

The extract retains **320 complete handoff checkpoints** across both successful
pairs and both execution modes, alongside all source input/completion, journal,
CPU-data, admission and descriptor observations. Thirty-six baseline comparisons
preserve Linux outputs, CPU effects, operation counts, registration counts and
migration outcomes against the two preceding pending-defer runs. Extra old
reservations/reclaims change duplicate/stale request counts and writer tickets.
Those old opaque histories are not claimed equal; the new complete histories
are compared with separate native execution.

## Admission, raw attempts and timing

The first regression attempt,
`results/rt-pending-handoff-runtime-20261013-01/`, stops at the host C++ build:
`handoff_claim` was set but unused in the serial configuration. No guest starts,
and no verifier or execution outcome is assigned to that attempt. Guarding the
flag with the actual claim-race mode repairs the build. The first attempt retains
its source/build output; the successful regression has a fresh result directory.

The primary manager again processes **10,759 instructions**; replacement
variants **11,746/11,747**, independent owner **1,404**, under the unchanged
1,000,000 limit. The 156 retained admission rows include every successful
original-source global check and the expected incomplete-entry metadata
refusals. Original provider and full source component objects remain
byte-identical to the preceding pair. Manager executable sections and their
relocations match in the primary and both replacement variants; the independent
owner matches too. Generated debug directories can change full ELF bytes. No
source-function admission gain or runtime-code repair is claimed.

All guests use retained L1 Linux 7.1.8 #6 SMP PREEMPT, four CPUs and 1 GiB,
Clang/LLD 18.1.3, image SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
Image, canonical IR/BTF and libbpf archive are read in place. This workstream runs no
whole-image batch and adds no KOperation or native route.

| Primary phase | Native median | Compiled median | Samples |
|---|---:|---:|---:|
| Layout publication | 20.400 us | 4.985 us | 8 |
| Closed interval through publication | 1.221070 ms | 1.2782325 ms | 8 |
| Ordinary accepted entry | 212.405 us | 272.484 us | 128 |
| Regression manager publication | 1.375 us | 21.550 us | 8 |

These separate guests share a host. Ordinary timing includes transport, CPU
pinning, runtime entry/input checks, observations, CSV writes and refusal
controls. It does not measure a bare Linux call or establish zero overhead.
There is no new source-call lookup or accounting; source objects and runtime
instructions are unchanged. No cross-run speedup or isolated cost is attributed
to the new sequence; handoff itself is counted rather than separately timed.

Primary native/compiled traces record 8,281/9,983 Linux allocator calls,
including 4,930/6,273 BusyBox calls, with no recorded `LOST`. Those live kernel
calls are separate from the 336 private component calls. WK's last completed
BusyBox line remains 53/1,012 admitted with closure. Original caller binding,
all-context/reference discovery and source callback/timer/work/ops registration
idioms remain open; executed BusyBox replacement share remains zero.

Each cited raw directory retains compressed guest output, verifier logs, exact
inputs and build work. `pending-handoff-*.csv` retains the complete records and
key data; every CSV is below 1 MB. The README gives reproduction commands.
The failed expanded work is compressed after this analysis and extracts are
pushed. The existing paired-state lesson records this composition; no new
safety rule follows from the finite differential.
