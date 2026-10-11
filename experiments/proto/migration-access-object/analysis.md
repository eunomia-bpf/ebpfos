# The outer call owned A while its helper used B

[Nested access](../migration-nested-access/README.md) measured a direct helper
using the field address covered by its caller's reservation on the same object.
This next question separates those objects. Both remain alive; no deletion,
key reuse, pointer export or code rebinding occurs. The measured issue is which
object's field interpretation a reservation keeps stable during migration.

`results/proto-migration-access-object-20261011-01/` retains executed sources,
commands, native/BPF/loaded-JIT disassembly, guest serial and archives,
kernel/CPU identities, cases, object states, actor reports, map/BTF metadata,
complete verifier logs and actual loaded bytes. [Attempts](attempts.csv)
accounts for both separate KVM executions. Builds, both guests and the first
independent extraction succeed; this is the only attempt. Primary compressed evidence remains;
only disposable build and guest work is removed after publication.

Both boots reuse `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`:
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 SMP PREEMPT_DYNAMIC, built October 3
with GCC 13.3.0 and GNU ld 2.42. The image contains project services; the ordinary
TC fixture uses stock map, atomic, loop-helper, verifier and JIT paths. Clang
18.1.3 compiles the same C bodies natively and for BPF at `-O2`, with
`-target bpf -mcpu=v3 -g` for BPF. The static C++ controller uses libbpf's C API.
QEMU 8.2.2 runs KVM with `-cpu host -smp 4 -m 1024` on an AMD EPYC 7R12.
Neither guest records WARNING, BUG, Oops or an unstable-clock notice. No timing
claim is made; no canonical IR, BTF or image is copied.

Compiled mode uses ARRAY maps: two distinct 40-byte state values, A at key 0
and B at key 1; a 32-byte hold record; and two 272-byte actor reports.
[Maps](maps.csv) and all [43 BTF fields](layouts.csv) match every load. Native
mode uses two local records in a separate Linux guest. Both objects have the
same BTF record layout; a scalar version chooses the counter/marker meaning.
This explicit protocol fixture is not automatically generated Linux migration
or a compiled replacement runtime. The helper is a compiled direct BPF call.

Each object's version word independently holds layout bits original=0,
closed/busy=1 or ready=2 and an access count in units of 4. CPU 2 reserves A
from 0 to 4. The target-reservation policies also reserve B from 0 to 4 before
selecting B's counter address. The other policies select that address from
original=0 without reserving B, relying on A's reservation. CPU 2 increments
A's counter and holds before calling the helper on B.

CPU 1 closes B with atomic OR of busy=1, keeping any count in B's own word.
New independent writes to B reject with 16. COPY checks that B's full word is
1, meaning closed with zero active accesses. It does not inspect A's count.
The helper later increments through B's saved counter address and records its
returned value in B's sum and update count. The outer call releases any B
reservation after helper return, then releases its A reservation. The control
records actual invocation return separately from the hold's completion flag.

| Policy | A / B words while held | B closure | Early copy | Helper updates |
|---|---|---|---|---|
| No migration | 4 / 4 | None | None | B counter |
| Rely on other object's access | 4 / 0 | B 0 to 1 | Succeeds; publishes 2 | Migrated B marker |
| Reserve target object | 4 / 4 | B 4 to 5 | Rejects with 16 | Original B counter |
| Return before target close | 4 / 0 | After outer return, B 0 to 1 | None | Original B counter |

In the failing policy, B's zero count authorizes the copy while A's reservation
is still live. Migration swaps B's counter and marker with atomic word loads
and stores, then publishes ready=2. The swap is two stores, not an atomic pair;
the helper remains held throughout both. Its saved offset 0 now names B's
marker. All addresses remain within live map values, and all updates execute.
The separate-B-reservation control actually attempts early copying, which
rejects at B's word 5. The helper updates B's original counter, releases 5 to 1,
and copying after outer return succeeds. Waiting for outer return also protects
the original counter address in the third control, without repairing its
missing target reservation. READ/WRITE/READ then run on B's current layout.

Trial 0 starts at A counter 20 / marker 2000 and B counter 100 / marker 1000.
Outer +1 leaves A counter and sum 21, update count 1, under every policy.
The helper's +3 should return 103; a biased read returns 117; fresh +5 returns
108; final read returns 122. Correct B state is counter 108, marker 1000,
sum 211 and update count 2. Relying on A's access instead makes the helper
return 1003, the next read 114, fresh write 105 and final read 119. B finishes
counter 105, marker 1003 and sum 1108. Both controls preserve the unchanged
observations. Migrated B finishes ready=2 and A finishes original=0; completed
calls and balanced A releases do not establish correct B access.

`extract.py` independently derives every field of [128 cases](cases.csv),
[3,072 shared object snapshots](stages.csv) and [256 actor reports](reports.csv),
compares native/JIT exactly and compares logical values against the actual
unchanged cohort. [Summary](summary.csv) distinguishes B's failures from A's
correct state and expected copy/late-write rejections from unexpected errors.
Each guest executes 480 entries: 64 outer calls, 112 ordinary B-write attempts
(48 reject), 128 B reads, 48 closures, 64 copy attempts (16 reject, 48 succeed)
and 64 diagnostic releases. All 64 nested helpers update B. A, separately
reserved B and fresh B writers make 160 reservations and 160 releases in total;
all 64 held outer calls return. The EAGAIN=11 paths are unexercised. Source
rejection 16 is recorded separately from the TC return of zero and successful
test-run syscalls.

The controller initializes both objects before entry; compiled code performs
all later shared writes. Native shared words use atomics. CPU 1 and CPU 2 have
separate reports read after actual invocation return; the held report is read
only after join. Both objects are sampled at stable controlled boundaries.
Stock `bpf_loop` uses a stack context for a finite diagnostic hold; this
establishes no production wait bound or source-work truncation.

All [64 admissions](admission.csv) load 402 BPF instructions and 2,134 JIT
bytes in three functions, matching actual queried lengths and saved bytes.
Verification processes 5,473 instructions with 332 total and 367 peak states,
at the unchanged 1,000,000 work limit. Complete level-two logs are 2,545,261
bytes each; the inherited 16 MiB diagnostic buffer does not saturate.

Using an outer reservation is safe for the demonstrated layout boundary only
when it covers the helper's target object. Separately reserving B adds one
reserve/release pair to the outer path and leaves both shared record layouts
unchanged. It establishes no ordinary-reader snapshot, general object-set
analysis or transferable permit. Only two live objects, one helper and one
migration are measured. Arbitrary object graphs, locks/RCU, owner death,
count overflow, automatic lowering, relative performance, general quiescence
and code retirement remain open. The existing migration lesson is extended;
no product or verifier rule is added.
