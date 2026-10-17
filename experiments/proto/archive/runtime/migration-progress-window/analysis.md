# Result and measured scope

[Prefix re-entry](../migration-prefix-reentry/README.md) recorded phase 1
before returning and restarting; its phase-check control skipped that
completed prefix. It left the interval inside the prefix unmeasured. Here
the original invocation really remains active after overwriting a source
field and before recording completed progress. A second invocation runs
on another CPU during that interval. No fault or exception is injected.

The 40-byte record originally has counter in word0 and marker in word1,
plus sum, call count and version. A successful atomic claim publishes busy
and records claimed=1 in a 24-byte journal. That journal represents the one
elected migration; two invocations attempting its continuation use distinct
observation slots. The prefix normally requires phase 0, saves word0 in the
journal, replaces word0 with word1, then records phase 1. Its original
CPU-2 invocation is held between replacing word0 and recording phase 1.
The phase-after-store policy permits CPU-1 re-entry at phase 0. The
reservation policy first compare/exchanges phase 0 to copying=3; re-entry
sees 3 and skips. The return-first control withholds re-entry until release
and thread join, then sees phase 1 and skips. Only after joining the original
does CPU 2 apply the suffix, record phase 2 and publish ready. A CPU-1 read,
CPU-2 counter write and final CPU-1 read then compare observable results.

| Policy, per guest | Trials | Re-entry before original return | Duplicate prefixes applied | Wrong final counters |
|---|---:|---:|---:|---:|
| No migration | 16 | 0 | 0 | 0 |
| Phase after store | 16 | 16 | 16 | 16 |
| Reserve before store | 16 | 16 | 0 | 0 |
| Join before re-entry | 16 | 0 | 0 | 0 |

Trial 0 begins with counter 100 and marker 1000; the original increment
returns 101. The held prefix has saved 101 and changed word0 to 1000 while
word1 remains 1000. Its reached flag is 1, done flag 0, and the controller's
actual caller-return flag remains 0. In the after-store policy its phase is
still 0. CPU-1 re-entry saves current word0=1000 over 101, records phase 1
and returns 1000, while the original caller still has not returned. After
release the original prefix also returns the now changed saved value 1000.
The suffix publishes counter 1000; the reader with bias 14 returns 1014 and
the following write of 3 returns 1003. Final counter/sum are 1003/1104.
Both controls and the actual unchanged baseline instead read 115, write 104
and finish at counter/sum 104/205, marker 1000 and calls 2.

All shared record, journal and hold words use atomic loads and updates;
each report slot has one executing writer at a time. Native observation
does not read a live writer's report. This avoids introducing a native C
data race as an explanation of the mismatch. Atomicity of individual words
does not atomically checkpoint the sequence. Live snapshots sample the
held record/journal and actual caller-return flag before release; returns
and report slots are collected after joins. Every executed source entry
samples its CPU, and actual samples match CPU 2 or CPU 1 as requested.

The BPF hold uses a stack context containing the hold-map pointer, a stock
`bpf_loop` callback checking release, and at most 32 batches of four million
visits. Native uses the corresponding bounded C loop. This is diagnostic
instrumentation, not a proposed kernel migration wait or a source loop cap.
Release is compiled operation 6 and atomically publishes the release word, avoiding
whole-record host writeback during the hold. All 48 held prefixes per guest
reach the chosen point and return after release; timeouts are zero. No hold
timing or relative loop cost is claimed.

`extract.py` independently derives every case and snapshot from the inputs
and scheduled phases. The successful native/JIT pair matches 128 trials and
1,408 state rows exactly and compares all subsequent returns and state
with the actual unchanged baseline. The earlier native boot adds 64 trials
and 704 states and matches the later native boot exactly; the published
extract therefore contains 192 case rows and 2,112 states. Each completed
guest has 496 source entries: 128 writes, 128 reads, 48 claims, 96 prefix
attempts, 48 suffixes and 48 releases. Prefixes apply 64 times and skip 32
times. Expected corrupt histories are separate from zero unexpected
execution errors and recursion misses.

Clang 18.1.3 builds native C and BPF v3; C++ uses libbpf's C API. QEMU 8.2.2
uses KVM, host CPU, four vCPUs and 1 GiB. Both attempts reuse Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63, GCC 13.3.0 / GNU ld 2.42,
image SHA-256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
The existing image contains project services; ordinary scalar arrays,
atomic instructions and `bpf_loop` use the stock verifier/JIT. All 64
corrected loads have 252 BPF instructions, 1,486 JIT bytes and two functions,
processing 1,180 instructions with 89 total states / 151 peak states.
All logs retain the unchanged one-million-instruction work limit. Actual
maps have four-byte keys: state 40 bytes/one entry, journal 24 bytes/one
entry, hold 32 bytes/one entry, reports 160 bytes/two entries. BTF state
members occupy offsets 0, 8, 16, 24 and 32.

Attempt `results/proto-migration-progress-window-20261011-01/` completes
native execution, then its first compiled load rejects with -13:
`R3 type=map_value expected=fp`. It processes 227 instructions / 18 states
with the unchanged work limit. There is no loaded program or JIT execution
for that attempt. The callback context was corrected to a stack record
containing the same hold-map pointer. Attempt
`results/proto-migration-progress-window-20261011-02/` builds and completes
both native and compiled boots with controller exit 0. Admission.csv retains
all 65 attempts, leaving loaded-code sizes empty for the rejection;
attempts.csv retains all four guest outcomes. Both raw directories retain
compressed serial streams, guest archives, executed source/transport
snapshots, compiler output, native disassembly, BTF/IR, full verifier logs,
available loaded-code dumps and function lengths, CPU observations, map
descriptions, image configuration/version and commands.

Native uses fixed C++ stack records and the same C field-operation bodies,
not native kernel allocations or maps. The BTF wire record is unchanged;
progress tags and migration are explicit fixture code. No module, native
fallback, generated migration or product change is used. All compressed
primary evidence remains retained. Reservation protects this measured
interval but does not restore partially written fields if its owner fails,
prove general liveness, or establish recovery after interruption or faults.
The continuation-replay lesson is extended for re-entry before progress
publication, rather than creating another lesson for repeated effects.
