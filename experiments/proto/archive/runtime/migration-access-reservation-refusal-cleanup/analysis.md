# Cleanup subtracted accounting that a refused reservation never acquired

The [previous overlapping-submission test](../migration-access-overlapping-submissions/README.md)
left general claim contention open. The
[earlier comparison test](../migration-access-enrollment-compare/README.md)
changed positive pending one to zero by completing the last continuation, and
its failed comparison returned without cleanup. This experiment keeps pending
positive: another producer successfully adds work while the held producer
retains its older sample. The question is whether refusal cleanup may remove a
contribution after that compare-and-increment never succeeded.

The parent takes one reservation (version 0→4), publishes key 0, increments the
counter and returns. Closing admission changes 4→5; initial copying rejects 16.
CPU 2 observes group access held and pending one, constructs key 1's record and
holds before comparing pending 1→2. CPU 1 independently reserves 1→2 and really
inserts key 2 into the capacity-three HASH map. Copying during the hold rejects
16 under all policies. CPU 2 resumes: its comparison expects one, receives two
and leaves pending unchanged. The rejected attempt has added no contribution
and does not call the publication helper; key 1 remains absent.

Subtraction during this refusal changes current pending 2→1 anyway. That count
originally protected key 0 and the competing key 2; one contribution now lacks
accounting. Key 0 completes, updates the counter, subtracts 1→0 and releases
access 5→1 while key 2 is active. Copying succeeds, swapping counter and marker.
Key 2 then uses its saved old offset, updates the marker and subtracts pending
0→18446744073709551615. Premature copying and the wrong-field update occur
before this unsigned underflow.

Returning 11 without touching the count preserves pending two. Key 0 completes
2→1 and retains access, so intervening copying rejects 16. Key 2 updates the
counter, completes 1→0 and releases access; copying then succeeds. The control
instead executes CPU 2's reservation before holding: it succeeds 1→2, then CPU
1 reserves 2→3 and publishes key 2. CPU 2 later really publishes key 1. Key 0,
key 2 and key 1 complete 3→2→1→0, retaining access until the last update. This
control executes a successful count comparison, not a retry after refusal.

| Policy | Held comparison / refusal cleanup | Copy after key 0 completes | Final result |
|---|---|---|---|
| Subtract after refusal | Expects 1, receives 2; subtracts unowned 2→1 | Succeeds with key 2 active | Marker changed, competing update missing, pending UINT64_MAX |
| Leave after refusal | Same failed comparison; pending stays 2 | Rejects 16 | Both published continuations correct; pending 0 |
| Reserve before competitor | Held reservation succeeds 1→2; competitor then reserves 2→3 | Rejects 16 | All three published continuations correct; pending 0 |

All sixteen cases per policy per guest follow these transitions. Trial zero
starts at counter 100, marker 1,000, parent +1, key 0 +3, attempted key 1 +5 and
competing key 2 +7. Subtraction after refusal gives counter 104, marker 1,007,
key 2 return 1,007 and read 118 with bias 14; the published +7 should have reached
the counter. Untouched refusal gives counter 111, marker 1,000 and read 125;
key 1's +5 was legitimately never published. The reserve-first control publishes
that additional work and gives counter 116, marker 1,000 and read 130. Each
policy is checked against its actually published updates. All end at ready
version two, with every present record inactive and group access inactive.
Each takes/releases exactly one reservation, including the corrupted cases.
Balanced totals do not establish that access lasted through the final field use.

Only attempt: `results/proto-migration-access-reservation-refusal-cleanup-20261011-01/`.
Each guest executes 48 trials / 672 entries: 48 parents, 48 closures, 96
submission attempts, 48 hold releases, 144 continuation attempts (112 complete,
32 missing-record refusals), 240 copy attempts (48 migrations, 192 refusals)
and 48 reads. All 48 parent, 48 competing and sixteen held publications succeed;
there are no publication failures. Sixty-four count reservations succeed and
32 are refused. Sixteen refused attempts subtract unowned accounting. Native/JIT
match 96 cases, 1,440 snapshots and 192 actor reports. The extractor reconstructs
every count, record, field and return, including unsigned wrap. First builds,
both guests and first extraction pass; timeouts, recursion misses and unexpected
errors are zero. Source 11 reports the unsuccessful comparison, not a map error.
Source refusals remain distinct from TC return zero and test syscall success.

Compiled maps hold 40-byte state, three 24-byte HASH records, 32-byte hold
control and two 152-byte reports. Queried properties and all 31 BTF fields/offsets
agree. The publication-attempted flag distinguishes a skipped helper from its
zero return; record presence independently confirms the accepted set. Native
runs the same C body with ordinary state and a real kernel HASH map. Its
publication adapter uses libbpf's kernel map API; its continuation adapter
reflects native active-record stores into the map. Adapter writes are not
source publications. Each invocation has its own record snapshot. Neither
guest injects a failed comparison or map result: CPU 1's actual atomic increment
causes CPU 2's stale comparison to fail. Records and schedules are explicit
fixture inputs, not generated Linux workqueue items. The inherited bounded
diagnostic hold uses stock bpf_loop without truncating source work.

All 48 stock loads admit 497 BPF instructions / 2550 JIT bytes /
2 functions. Verification processes 2514 instructions,
177 total and 240 peak states at unchanged 1,000,000 work limit.
Complete level-two logs are 1161391 bytes each within the inherited 16 MiB
logger. Saved translated/JIT bytes and function lengths match queried sizes.
Clang 18.1.3 builds native x86 and BPF `-mcpu=v3` at O2; C++ links the canonical
static libbpf archive in place. Archived [transport](../../../../../archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py)
changes only its host archive deadline 240→600 seconds as in the earlier
transport retry, without changing verifier or hold limits.

The image is read in place from
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Linux reports `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / ld 2.42. QEMU 8.2.2 uses KVM, host CPU, four CPUs and 1,024 MiB.
The image contains project services; this uses ordinary TC/map/atomic/helper
verifier and JIT paths. Both boots report unstable tracing clocks and switch
to the global clock; notices remain in kernel logs and `boot-notices.json.gz`.
Neither reports WARNING, BUG or Oops. No timing or product-kernel boot claim.
Compressed sources, IR, objects, machine bytes and all logs remain retained.

Cleanup must follow what the attempt acquired: a rejected reservation has no
pending contribution to subtract, while failed publication after a successful
reservation does. Only these finite contention schedules are measured. Retries,
general simultaneous claim contention, cancellation of multiple submissions,
ownership-word/group reuse, other allocation failures, owner death, source
lock/RCU discipline, generated continuations, real workqueue drain, whole-call
quiescence and code retirement remain open. Counts are diagnostics, not a
product per-call charge. No compiler, kernel or verifier rule changes.
