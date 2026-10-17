# Correct final state concealed an incorrect read in flight

[Access counts](../migration-access-count/README.md) measured overlapping
writers and erroneous shared releases. This next question measures a reader
that needs two logical fields, with a correctly balanced single reservation
released at the wrong point. [Retained-object field reads](../archive/typed-memory/entry-object-fields/README.md)
previously measured ordinary field updates across a retained reference; here
migration changes which field a saved address names.

`results/proto-migration-read-release-20261011-01/` retains executed sources,
commands, native/BPF/loaded-JIT disassembly, guest serial and archives,
kernel/CPU identities, cases, shared states, actor reports, map/BTF metadata,
complete verifier logs and actual loaded bytes. [Attempts](attempts.csv)
accounts for both separate KVM executions. Builds, both guests and the first
independent extraction succeed; this is the only attempt. Primary compressed evidence remains;
only disposable build and guest work is removed after publication.

Both boots reuse `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`:
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 SMP PREEMPT_DYNAMIC, built October 3
with GCC 13.3.0 and GNU ld 2.42. The test image contains project services;
the ordinary TC fixture uses stock map, atomic, loop-helper, verifier and JIT
paths. Clang 18.1.3 compiles the same C bodies natively and for BPF at `-O2`,
with `-target bpf -mcpu=v3 -g` for BPF. The static C++ controller uses libbpf's
C API. QEMU 8.2.2 runs KVM with `-cpu host -smp 4 -m 1024` on an AMD EPYC 7R12.
The compiled boot marks TSC unstable due to inter-CPU skew; neither guest
records WARNING, BUG or Oops. No timing claim is made. No canonical IR, BTF
or image is copied.

Compiled mode uses ARRAY maps: a 40-byte counter/marker/sum/calls/version
record, a 32-byte hold record and two 224-byte actor reports. [Maps](maps.csv)
and all [37 BTF fields](layouts.csv) match every load. Native mode uses local
records in a separate Linux guest. This explicit scalar protocol fixture is
not automatically generated Linux migration or a compiled replacement runtime.
One admitted entry selects fields from the scalar layout version; code bindings
are not replaced. The object stays allocated at the same address.

The low two bits of the version word mean original=0, busy=1 or ready=2.
An accessor reserves the full observed word by CAS to word+4 and releases by
subtracting 4. CPU 2 reserves 0 to 4, selects counter offset 0 and marker offset
8, reads the counter and holds before loading the marker. In the early-release
policies it releases 4 to 0 before that hold. The other policies keep their
reservation until the marker is loaded. The source returns counter + 3*marker
+ bias so both field observations contribute to a visible result.

| Policy | Reservation while held | Claim while held | Held pair |
|---|---|---|---|
| No migration | 4 | None | Counter, marker |
| Release before second load | 0 | 0 to busy=1 succeeds | Counter, counter |
| Reserve through second load | 4 | Expects 0, observes 4 and fails | Counter, marker |
| Return before claim | 0 | None; claim after actual return | Counter, marker |

Migration swaps the words using atomic word loads and stores, then publishes
ready=2. The swap is two stores, not an atomic pair; CPU 2 stays held throughout
both stores in the failing policy. Its marker address at offset 8 now names
the counter. Its first counter value is already saved, so the pair contains
that counter twice. The retained-reservation control instead loads the marker
before releasing; migration retries successfully after reader return. The
return-first control also preserves the pair, despite releasing early, by
waiting for the actual invocation before claiming. A following single-field
READ, WRITE and fresh pair read run after the held reader returns and any
migration finishes. The fresh writer and pair reader reserve and release their
actual layout, and all of these later observations are correct.

Trial 0 starts at counter 100 / marker 1000 with bias 14. The unchanged held
pair is (100,1000), returning 3114; early migration gives (100,100), returning
414. Under every policy, the following single-field read returns 114, write
+1 returns 101, and final pair (101,1000) returns 3115. Final counter 101,
marker 1000, sum 101 and calls 1 all match. Migrated policies finish ready=2
with balanced reservations. Final-state comparisons therefore miss this
incorrect read. Every accessed address remains within the live record's bounds.

`extract.py` independently derives every field of [128 cases](cases.csv),
[1,280 shared snapshots](stages.csv) and [256 actor reports](reports.csv),
compares native/JIT exactly and compares pair values, returns and logical
state against the actual unchanged cohort. [Summary](summary.csv) records 16
wrong held pairs and returns per guest, but zero wrong later reads, writes,
pairs or final states. Each guest executes 432 source entries: 64 writes,
64 single-field reads, 128 pair reads, 64 migration claims, 48 copies and
64 diagnostic releases. All 192 access reservations succeed and all release;
all 64 held readers return. No source EAGAIN=11 or EBUSY=16 path is exercised;
the blocked migration claim returns observed word 4. TC returns and all
test-run syscalls succeed.

The controller initializes state only before entry; compiled code performs
all later shared writes. Native shared words use atomic accesses. CPU 1 and
CPU 2 have separate reports, read after each invocation actually returns;
the held report is read only after join. Shared snapshots occur at stable
controlled boundaries. Actual invocation completion is recorded separately
from the diagnostic hold's done flag. Stock `bpf_loop` uses a stack context
for the finite diagnostic hold; this establishes no production wait bound or
source-work truncation.

All [64 admissions](admission.csv) load 364 BPF instructions and 1,867 JIT
bytes in two functions, matching actual queried lengths and saved bytes.
Verification processes 9,940 instructions with 450 total and 503 peak states,
at the unchanged 1,000,000 work limit. Each complete level-two log has
4,507,842 bytes; the inherited 16 MiB diagnostic buffer does not saturate.

A release after one field load does not cover later field loads merely because
that reader never modifies the data. Keeping the reservation through both
loads protects this measured boundary with the same shared record. The
reservation does not establish a snapshot against ordinary concurrent writers;
none modifies data between these two loads. Only one reader and one migration
are measured. Arbitrary readers/writers, count overflow, owner death, source
locks/RCU, automatic lowering, relative performance, general access quiescence
and code retirement remain open. The existing migration lesson is extended;
no product or verifier rule is added.

Publication preflight rejects a concurrent V progress-row edit before staging.
The prototype and existing lesson are published in 19 explicit paths; PX2's
row follows separately once that foreign edit is committed. The first normal
push reports a shared main-ref lock race; normal retry and remote ancestry
confirm that the prototype is already on main. Compressed publication logs
retain the rejected preflight, actual committed paths and remote checks.
