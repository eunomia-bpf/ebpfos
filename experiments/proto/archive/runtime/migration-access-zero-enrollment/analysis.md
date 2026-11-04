# An active reservation outlived the decision to release it

The [descendant test](../migration-access-descendant/README.md) enrolled new
work before or after actual group release using serialized entries. Here the
release has not happened: the last completion has already reduced pending work
to zero, and another CPU tries to enroll while shared access still appears
active. This measures that earlier interval with two real overlapping entries.

The parent takes one reservation (version 0→4), updates the counter, publishes
key 0 with a saved counter offset and returns. Closing admission changes 4→5;
the initial copy rejects 16. CPU 2 claims key 0, increments the counter and
atomically subtracts its completion from pending work. A diagnostic hold pauses
it before the group-ownership CAS and access subtraction. The source's saved
subtraction result decides whether this was the last completion.

CPU 1's flag-only enrollment sees group ownership=1, increments pending work
0→1 and publishes key 1. CPU 2 still has a saved last-completion result; after
resuming it clears group ownership and releases access 5→1. Copying can now
swap the fields while key 1 remains pending. That descendant's saved offset
updates the marker. Its completion clears the pending count but cannot release
access again because group ownership is already zero. No count wrap or double
release causes the wrong-field update.

The nonzero-count policy also sees ownership=1 but refuses enrollment at
pending=0, returning 125 without publishing key 1. Its later inactive-record
continuation attempt also rejects 125. The early control uses flag-only
enrollment before CPU 2 starts: pending 1→2, then completion 2→1; CPU 2 retains
access and the descendant releases it after its update. That control measures
a successful enrollment into existing pending work. The guarded positive-count
CAS path, comparison retries and count changes during that CAS are **not
executed here**; the measured guarded behavior is rejection at zero.

| Policy | At CPU 2's hold | Enrollment | After CPU 2 returns / copy |
|---|---|---|---|
| Active flag only | Pending 0; ownership 1; version 5 | Accepts 0→1 | Ownership 0, version 1; copy succeeds with descendant pending |
| Nonzero count | Pending 0; ownership 1; version 5 | Rejects 125; no record | Ownership 0, version 1; copy succeeds with no pending work |
| Enroll before completion | Pending 1; ownership 1; version 5 | Already accepted 1→2 before completion | Ownership 1, version 5; copy rejects until descendant finishes |

The copy attempted during the hold rejects 16 under all policies: the defect
becomes visible only when the last completion resumes and releases access.
Sixteen trials per policy per guest follow these transitions exactly. In trial
zero, counter 100, marker 1,000, parent +1 and first continuation +3 give 104.
The accepted descendant +5 should give counter 109 and return 109. Flag-only
late enrollment instead leaves counter 104, marker 1,005 and descendant return
1,005; final read with bias 14 is 118 rather than 123. Rejected enrollment
correctly leaves counter 104, marker 1,000 and read 118. Its smaller counter
reflects explicitly rejected work. The early control gives 109, 1,000 and 123.
Parent and first-completion returns remain correct under every policy. Final
version is ready=2, both records are inactive, pending work and group ownership
are zero, and each trial takes/releases one reservation even in corrupted cases.

Only attempt: `results/proto-migration-access-zero-enrollment-20261011-01/`.
Each guest executes 48 trials / 528 entries: 48 parents, 48 closures, 48
enrollment attempts (32 accepted, 16 rejected), 96 continuation attempts (80
completed, 16 rejected), 48 hold releases, 192 copy attempts (48 migrations,
144 rejects) and 48 reads. All 48 CPU 2 holds are observed before return, with
32 holding a zero pending count. Native/JIT match 96 cases, 1,248 state rows
and 192 actor reports. The extractor reconstructs every transition, record,
field and return, including accepted updates missing from the final counter.
First builds, both guests and first extraction succeed; timeouts, recursion
misses and unexpected errors are zero. Expected source rejections are distinct
from the TC return zero and test syscall success.

Four ARRAY maps hold 40-byte state, two 24-byte continuations, 32-byte hold
control and two 112-byte reports. Actual queried map properties and all 26 BTF
fields/offsets are checked. Native runs the same C field body over ordinary
storage in its separate Linux guest. Records and scheduling are explicit
fixture inputs, not generated continuations or Linux workqueue items. The
bounded diagnostic hold uses the inherited stock bpf_loop helper in compiled
execution; it does not truncate source work.

All 48 stock loads admit 357 BPF instructions / 1906 JIT bytes /
2 functions. Verification processes 1374 instructions,
98 total and 146 peak states, at the unchanged 1,000,000
work limit. Complete level-two logs are 554951 bytes each within the
inherited 16 MiB logger. Queried machine-code sizes agree with saved translated
bytes, JIT bytes and per-function lengths.

Clang 18.1.3 builds BPF `-mcpu=v3` and native x86 at O2; C++ links the existing
canonical static libbpf archive in place. The runner archives and reuses
[transport](../../../../../archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py), with only its archive deadline changed
from 240 to 600 seconds as in the earlier publication-window retry. This is
host evidence transport, not a verifier budget or hold limit. Both original
and used transport sources are retained. The image is read in place from
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Linux reports `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / ld 2.42. QEMU 8.2.2 uses KVM, host CPU, four CPUs and 1,024 MiB.
The image contains project services; this uses ordinary TC/map/atomic/helper
verifier and JIT paths. Neither boot reports WARNING, BUG, Oops or unstable
clock notices. No timing or product-kernel boot claim is made. Compressed
source, objects, IR, machine bytes, build identities and guest/verifier logs
remain untracked and retained.

A group can still hold access after its last completion has selected release.
The ownership flag alone cannot authorize revival of zero pending work. This
controlled refusal boundary does not establish general concurrent enrollment,
positive-count retries, publication ordering, cancellation, allocation failure,
owner death, real workqueue drain, source lock/RCU discipline, generated
continuations, whole-call quiescence or code retirement. Counts remain a
diagnostic, not a product per-call charge. No compiler, kernel or verifier rule
changes.
