# A descendant appeared after the group's last access release

The [sibling test](../migration-access-siblings/README.md) started with two
pending continuations. The [partial group test](../migration-access-partial-group/README.md)
measured failed submission of the second planned child. Here the parent returns
with only one continuation: that continuation creates new work while completing.
The question is whether the new descendant must join the group before the
current continuation can release its last protection.

The common C body takes one reservation by CAS, increments the counter,
initializes key 0 and sets remaining work and group ownership to one. Key 1 is
inactive. Admission then closes (version 4→5), and the initial copy rejects 16.
The first continuation claims key 0, uses its saved counter offset and adds its
increment. Early enrollment increments remaining 1→2 and publishes key 1 before
subtracting its own completion. Late enrollment subtracts 1→0, releases the
group (version 5→1), then increments remaining 0→1 and publishes key 1. The
new record contains the same saved offset and a larger increment. It is real
newly published fixture work, not a previously pending sibling.

All entries are serialized on CPU 1, with a real return between them. There
are no held calls, body loops, cancellation, storage failure, count wrap,
record reuse or undo. A 48-byte ARRAY value contains two fields, version,
remaining work, enrollment policy and group ownership. A second ARRAY contains
two 24-byte records (offset, increment and active); a third contains a 104-byte
report. Native uses ordinary storage for the same C body, while compiled code
uses actual map values. Queried map properties and all 22 BTF fields/offsets
are checked. These records and scheduling choices are explicit prototype
inputs, not generated continuations or Linux workqueue items.

| Policy | After first continuation | Copy before descendant finishes | Descendant / later copy |
|---|---|---|---|
| Enroll after release | Remaining 1; group inactive; version 1 | Succeeds, swaps fields, ready=2 | Saved offset increments marker; final copy rejects 16 |
| Enroll before release | Remaining 1; group active; version 5 | Rejects 16 | Increments counter, releases 5→1; final copy succeeds |
| Finish before copy | First enrolls after release; descendant finishes next | Succeeds after both updates | No pending work at copy; final copy rejects 16 |

Admission closes before the first continuation under **all three policies**.
The control changes only when the descendant executes relative to copying.
It demonstrates why a schedule that happens to finish all work can hide the
late-enrollment defect. The group's ownership CAS prevents a second release:
late descendants do not subtract another reservation. No underflow creates
the wrong-field result.

All sixteen late-enrollment cases in each guest copy with an unreserved pending
descendant, lose its counter increment, change the marker and return the wrong
value. Early enrollment blocks that copy and preserves both updates. In trial
zero, counter 100, marker 1,000 and parent +1 give first continuation return 104.
The descendant +5 should return 109; following ordinary write +9 and read bias
14 should give counter 118, marker 1,000 and final read 132. Late enrollment
instead gives descendant return 1,005, counter 113, marker 1,005 and final read
127. Parent and first-continuation returns remain correct under every policy.
Every final state is ready=2 with remaining=0, inactive records, inactive group
and balanced reservations/releases. Those final counts miss the unsafe copy.

Two completed attempts are retained:

- `results/proto-migration-access-descendant-20261011-01/`: first builds,
  separate native/JIT guests and first independent extraction all pass.
  The inherited control label said `finish_before_close`, although the control
  executes after closure and finishes before copying. That name was inaccurate.
- `results/proto-migration-access-descendant-20261011-02/`: the C++ control label
  is corrected to `finish_before_copy`; both guests pass again. The final
  extractor reconstructs both attempts, checks native/JIT and repeat histories
  exactly, and passes on its first invocation. Cases/events keep the original
  name in `observed_policy` and use the corrected name in `policy`.

Only that string differs in the executed controller source. BPF objects,
native field-body objects, common field source, ABI, runner and transport are
byte-identical between attempts. The first archived extractor/log is retained
unchanged. This was a reporting correction, not a verifier or execution repair.

Each guest executes 48 trials / 480 source entries: 48 parents, 96 continuations,
48 closures, 144 copy attempts (48 migrations, 96 rejects), 96 reads and 48
following writes. Each creates 48 descendants, takes/releases 96 reservations,
and ends with 16 changed markers in the intentional negative cases. Across
both native/JIT pairs the CSVs retain 192 trials / 1,920 entries, four attempt
rows and 96 admissions. The independent extractor checks every reported
field, record, transition and return. TC return zero and syscall success remain
separate from source copy rejection return 16. Unexpected errors and recursion
misses are zero.

All 48 loads per compiled guest admit 267 BPF instructions /
1422 JIT bytes / 1 function. Verification processes
416 instructions with 28 total and 28 peak
states at the unchanged 1,000,000 work limit. Complete level-two logs are
120646 bytes each within the inherited 16 MiB logger. Saved translated
and JIT bytes and function lengths agree with queried sizes.

Clang 18.1.3 builds native x86 and BPF `-mcpu=v3` at O2; C++ links the existing
canonical static libbpf archive in place. The runner reuses and archives
[transport](../../../../../archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py), reading
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Linux reports `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / ld 2.42. QEMU 8.2.2 uses KVM, host CPU, four CPUs and 1,024 MiB.
The image contains project services; this fixture uses ordinary TC/map/atomic
verifier and JIT paths. None of the four boots reports WARNING, BUG, Oops or
unstable-clock notices. No timing or product-kernel boot conclusion is made.
Executed source, objects, IR, machine bytes, build identities, guest/verifier
logs and extraction output remain compressed and untracked.

Enrolling a descendant before subtracting the current completion retains this
group's protection across already-closed admission. Late enrollment merely
raises remaining work after ownership is gone. This measures controlled
serialized enrollment, not concurrent spawning, memory ordering, real workqueue
drain, failures, owner death, source lock/RCU discipline, automatically generated
continuations, whole-call quiescence or code retirement. The counts are a
diagnostic, not a proposed per-call product charge. No compiler, kernel or
verifier rule changes.
