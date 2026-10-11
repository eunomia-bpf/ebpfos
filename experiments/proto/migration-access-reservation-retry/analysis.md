# A successful atomic retry joined a group that had already finished

The [previous count-refusal cleanup](../migration-access-reservation-refusal-cleanup/README.md)
and [first count comparison](../migration-access-enrollment-compare/README.md)
returned without retrying. The [zero-enrollment test](../migration-access-zero-enrollment/README.md)
checked an active flag while the last completion held before releasing access.
Here a real failed comparison reaches one retry; all previous work may finish,
release access and allow migration before the retry samples its new expected
value. This asks whether successful comparison alone authorizes that value.

The parent takes one reservation, publishes key 0, increments the counter and
returns. Admission closes, version 4→5; initial copying refuses 16. CPU 2 saves
pending one, the old field offset and key 1's increment, then holds. CPU 1
reserves pending 1→2 and really inserts key 2. CPU 2 resumes: its first comparison
expects one, receives two and adds nothing. It holds again before sampling a
retry value. These holds run inside the same source invocation on CPU 2.

For both late-retry policies, key 2 completes 2→1, then key 0 completes 1→0 and
releases group access 5→1. Copying succeeds and swaps counter and marker. The
unchecked retry reads zero, compares 0→1 successfully and really publishes key
1 with its retained old offset. Its later continuation changes the marker
instead of the counter. Completing 1→0 does not release access again because
the group flag is already zero. No count underflow occurs. Refusing zero instead
returns 125 before the retry comparison and publication helper; the accepted
key 0 and key 2 updates remain correct.

The positive-retry control completes only key 2 before retry. Pending stays one,
key 0 is still active and copying refuses 16. The retry resamples one and
successfully compares 1→2, even though its first comparison previously failed.
Key 1 publishes; key 0 completes 2→1, copying still refuses, then key 1 completes
1→0 and releases access before copying. This executes a useful successful retry.
No group is reopened or reused in this control.

| Policy | Resampled retry | Publication | Result |
|---|---|---|---|
| Accept zero | CAS 0→1 succeeds after copying | Key 1 really inserted | Marker changed; published counter update missing |
| Refuse zero | Return 125; no retry CAS | Helper skipped; key 1 absent | All accepted updates preserved |
| Retry positive | CAS 1→2 succeeds while key 0 remains active | Key 1 really inserted | All three continuation updates preserved |

All sixteen cases per policy per guest follow these transitions. Trial zero
starts with counter 100, marker 1,000, parent +1, key 0 +3, key 2 +7 and attempted
key 1 +5. Accepting zero gives counter 111, marker 1,005 and read 125 with bias
14; the published +5 should have reached the counter. Refusing zero gives counter
111, marker 1,000 and read 125; +5 was never accepted. Retrying positive gives
counter 116, marker 1,000 and read 130. Every trial ends at ready version two,
zero pending, group flag zero, all present records inactive, and one reservation
and one release. Final totals and flags do not locate the last field access.

The first attempt, `results/proto-migration-access-reservation-retry-20261011-01/`,
completed 48 native cases / 672 source entries. Its controller expected 15
entries per case, but the schedule executes 14, so all 48 cases were reported
as failed and the controller returned 10. The runner stopped before starting a
compiled guest. The source fields, publications, counts and returns match the
corrected native histories. The corrected controller expects 14 and records its
first release only after CPU 2 reaches its second hold: the first run's release
snapshots observed hold one once and hold two 47 times. Extraction verifies
these exact two controller changes and accounts for that observation window.
Native/BPF source, objects and IR are byte-identical across both attempts.
No verifier or execution failure is inferred from the mistaken controller check.

The completed pair is `results/proto-migration-access-reservation-retry-20261011-02/`.
Both corrected guests pass. Each executes 48 trials / 672 entries: 48 parents,
48 closures, 96 ENROLL invocations, 96 hold releases, 144 continuation attempts
(128 complete, sixteen missing-record refusals), 192 COPY attempts (48 migrations,
144 refusals) and 48 reads. Forty-eight first comparisons fail; 32 retry
comparisons succeed and sixteen zero samples refuse before comparison. All 48
parent, 48 competitor and 32 held publications succeed; none fails. Native/JIT
match 96 cases, 1,632 snapshots and 192 reports. First extraction passes and
checks every report, field, count, record, return and accepted-update sum.
Diagnostic timeouts, recursion misses and unexpected execution errors are zero.
Source returns remain distinct from TC return zero and test syscall success.

The same C body runs natively with ordinary atomic state and a real kernel HASH
map, or as stock-admitted BPF with real map values. Native per-entry record
snapshots avoid sharing host record storage with the held invocation. The native
continuation adapter reflects active-field changes into its kernel map; those
adapter writes are not source publications. Queried maps match state 40 bytes,
pending three × 24 bytes, hold 32 bytes and two 168-byte reports. All 33 BTF
members and offsets agree. Reported publication attempts distinguish a skipped
helper from its zero result; map presence confirms accepted work. Source
comparisons fail because of actual competing atomic updates, without injected
results. One retry is explicit fixture code; no general retry loop is generated.

All 48 stock loads admit 501 BPF instructions / 2,603 JIT bytes / two functions.
Verification processes 2,821 instructions, 181 total states and 237 peak states
at the unchanged 1,000,000 work limit. Complete level-two logs contain 1,335,057
bytes each within the inherited 16 MiB logger. Saved machine bytes and function
lengths match queried sizes. Clang 18.1.3 builds native and BPF at O2, `-mcpu=v3`
for BPF; C++ links the canonical static libbpf archive in place. The inherited
bounded diagnostic holds use stock bpf_loop. Archived transport changes only
its host archive deadline 240→600 seconds, preserving verifier and hold limits.

The image is read in place from `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`,
SHA256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Linux reports `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / ld 2.42. QEMU 8.2.2 uses KVM, host CPU, four CPUs and 1,024 MiB.
The image contains project services; this experiment uses ordinary stock TC,
map, atomic and helper verification/JIT paths. None of the three boots reports
WARNING, BUG, Oops or unstable tracing clocks. No timing or product-kernel boot
claim. Compressed raw from both attempts remains retained.

A retry must reconsider the source condition for adding work, including a
newly sampled zero. Successful atomic replacement preserves equality with that
sample but cannot establish that a group still protects the saved field address.
Only these finite schedules and one retry are measured. Further retry contention,
count/group reuse, capacity, simultaneous cancellation, owner death, source
lock/RCU discipline, automatically generated continuations, real workqueue drain,
whole-call quiescence and retirement remain open. Counts are diagnostics, not a
product per-call charge. No compiler, kernel or verifier rule changes.
