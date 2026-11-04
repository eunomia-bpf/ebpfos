# A continuation released access before its publisher's last write

The [previous publication-failure test](../migration-access-publish-failure/README.md)
used serialized parent entries. This test measures a successful publication
while the parent remains active, with no storage failure, cancellation, record
reuse, counter overflow or undo. The earlier [progress window](../migration-progress-window/README.md)
concerned repeating a migrator's store; this test concerns a continuation
releasing its publisher's protection before that publisher finishes using a
field address.

The common C body reserves access by CAS, selects the original counter address,
and initializes a continuation with that offset and increment. Early publication
sets PENDING before a diagnostic hold; later publication sets it after the
counter write. A continuation claims PENDING→RUNNING, increments the saved
counter, sets DONE and subtracts one reservation. It can run under closed
admission because it uses transferred access. Ordinary new writes cannot.
The count uses an ordinary u64 with two low phase bits and increments of four;
no count boundary is approached.

CPU 2 executes the parent. CPU 1 executes all visitor entries, including release.
CPU 0 coordinates the held boundary. A finite stock `bpf_loop` hold uses a
16-byte stack context and a native equivalent. State and report reads are made
at ordered stable boundaries; the parent's private report is read only after
joining its actual call. Both completed-body and actual caller-return flags
are saved. The hold is diagnostic, not a production wait or liveness proof.

| Policy | Continuation while parent held | Close / first copy | After parent returns |
|---|---|---|---|
| Publish early | Completes, access 4→0 | 0→1 / succeeds, publishes 2 | Parent increments marker at old address; second continuation rejects 125 |
| Publish after last write | Rejects 125, access remains 4 | 4→5 / rejects 16 | Parent writes then publishes; continuation releases 5→1; second copy succeeds |
| Finish before closure | Parent already returned; continuation completes | 0→1 / succeeds | Repeated continuation/copy reject 125/16; fields stay correct |

All sixteen trials per policy in each guest follow those transitions. In trial
zero, counter 100, marker 1,000, parent +1 and continuation +3 produce the
correct counter 104. A following write +9 and read bias 14 produce counter 113,
marker 1,000 and final return 127. Early publication instead produces counter
112, marker 1,001 and final return 126. Its parent returns 1,001 instead of 101.
The early continuation's return is 103 because it precedes the parent write;
this ordering is recorded separately from the corrupted final fields. The
later-publication and finish-first controls have different first/second
continuation returns but identical parent return and final fields/read.

Each guest executes 48 trials and 480 source entries: 48 parents, 96 continuation
attempts (48 complete, 48 reject), 48 closures, 96 copy attempts (48 migrate,
48 reject), 48 diagnostic releases, 96 reads and 48 following writes. There are
96 reservations and 96 releases, including the following writes. Counts end at
ready=2 even in the corrupted cases. Balanced counts and successful completion
therefore do not establish that every protected field access finished before
copying. No independent late writer or cancellation is part of this test.

First attempt: `results/proto-migration-access-ready-20261011-01/`; its native
run passes all 48 cases. Its compiled guest begins exporting the result archive,
but the 240-second host transport deadline stops it before the end/completion
markers. The retained partial serial is 2,804,977 bytes. No compiled verdict or
source-entry credit is assigned to that incomplete archive. The runner retains
the original transport source and an exact version with only its deadline
changed from 240 to 600 seconds. The compiled-only retry under
`results/proto-migration-access-ready-20261011-02/` completes. Native and BPF
fixture objects and controller bytes are identical across attempts; no body,
hold, log level or verifier budget changed. Ubuntu
Clang 18.1.3 compiles the same C field operations at O2 for native x86 and
BPF `-mcpu=v3`. Native and compiled programs execute in separate Linux KVM
guests; the C++ controller uses the existing static libbpf archive in place.
The runner archives the original and locally adjusted [transport](../../../../../archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py) and reads
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place (SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`).
Linux identifies as `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / ld 2.42. QEMU 8.2.2 uses KVM, host CPU, four CPUs and 1,024 MiB.
The image contains project services; this fixture uses ordinary TC, map,
atomic, helper, verifier and JIT paths. It makes no pristine-image or product
kernel boot claim. None of the three boots reports WARNING, BUG, Oops or unstable-clock notices. No timing claim is made.

All 48 loads admit 313 BPF instructions / 1598 JIT bytes /
2 functions. Verification processes 5357 instructions, with
313 total and 364 peak states, at the unchanged
1,000,000 work limit. Level-two logs contain 2871886 bytes each within
the inherited 16 MiB logger. Saved translated and JIT bytes and function lengths
agree with actual queried program sizes. Actual map information records ARRAY
values of 24-byte state, 32-byte continuation, 32-byte hold, and 96-byte reports
(two private report keys). All 23 BTF fields and offsets match those extents.

The independent extractor reconstructs every state boundary, report, count and
return and compares exact native/JIT histories: 96 trials, 1,152 snapshots and
192 reports. TC return zero and syscall success remain separate from source
errors 125/16. First builds, first native run, compiled-only retry and first extraction
succeed; the earlier incomplete compiled export remains in the attempts table. Source,
IR, objects, machine bytes, identities, verifier/guest logs and extraction
output remain compressed and untracked. Unexpected errors, hold timeouts and
recursion misses are zero.

A transferred reservation must cover the parent's remaining accesses as well
as the child's. Making the record consumable after the last write prevents this
particular early release. This test does not arrange consumption between that
publication and the parent's actual return, prove general memory ordering, or
implement source workqueues, generated continuations, owner-death recovery,
source lock/RCU discipline, whole-call quiescence or code retirement. It adds
no product per-call charge and changes no compiler, kernel or verifier rule.
