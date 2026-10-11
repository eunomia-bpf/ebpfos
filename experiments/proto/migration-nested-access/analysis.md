# A helper continuation was treated as a new caller

[Access counts](../migration-access-count/README.md) and
[read reservations](../migration-read-release/README.md) measured independent
accessors. This next question holds a call between its own update and a direct
helper that performs the next update. The outer call keeps its reservation;
the helper does not need a new lifetime to finish the same object operation.

`results/proto-migration-nested-access-20261011-01/` retains the first build
and complete native run. Its first BPF load rejects with EACCES=-13:
`R5 bitwise operator &= on pointer prohibited`, after 314 processed
instructions at the unchanged 1,000,000 work limit. No BPF entry executes.
The complete 119,270-byte log does not saturate the 16 MiB buffer. LLVM 18
lowers the choice between the outer field pointer and NULL into a pointer-mask
sequence before the helper call. The disassembly retains the flag mask,
negation and AND with the pointer. That verifier refusal occurs before the
nested-call question can execute; it is not evidence about migration behavior.

The prototype expresses acquiring and using outer access as two separate
non-inlined direct helpers, with the same updates, errors and releases. This
changes only its C fixture; it is not a product compiler repair or bytecode
rewrite. `results/proto-migration-nested-access-20261011-02/` retains the
repeated native and compiled KVM runs. [Attempts](attempts.csv) accounts for
the complete first native run, refused first compiled load and final pair.
Compressed raw includes executed sources, build commands, native/BPF/loaded-JIT
disassembly, guest serial and archive, kernel/CPU identities, cases, shared
states, actor reports, map/BTF metadata, full stock logs and loaded bytes.
Primary evidence remains; only disposable work is removed after publication.

Both boots reuse `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`:
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 SMP PREEMPT_DYNAMIC, built October 3
with GCC 13.3.0 and GNU ld 2.42. The image contains project services; the
ordinary TC fixture uses stock map, atomic, loop-helper, verifier and JIT paths.
Clang 18.1.3 compiles the same C bodies natively and for BPF at `-O2`, with
`-target bpf -mcpu=v3 -g` for BPF. The static C++ controller uses libbpf's
C API. QEMU 8.2.2 runs KVM with `-cpu host -smp 4 -m 1024` on an AMD EPYC 7R12.
The final compiled boot marks TSC unstable due to inter-CPU skew; all four
boots have no WARNING, BUG or Oops. No timing claim is made; no canonical IR,
BTF or image is copied.

Compiled mode uses ARRAY maps: a 40-byte counter/marker/sum/calls/version
record, a 32-byte hold record and two 272-byte actor reports. [Maps](maps.csv)
and all [43 BTF fields](layouts.csv) match every final load. Native mode uses
local records in a separate Linux guest. This explicit scalar protocol fixture
is not automatically generated Linux migration or a compiled replacement
runtime. Code bindings are not replaced, and the object stays allocated at
the same address. The nested helpers are compiled direct BPF calls.

The version word's low two bits mean original=0, closed/busy=1 or ready=2;
each independently admitted accessor adds 4 and releases by subtracting 4.
CPU 2 reserves 0 to 4, selects counter offset 0, updates it by delta and holds.
CPU 1 closes admission with atomic OR of busy=1, retaining count 1 as word 5.
A new writer observes closed=1 and returns 16 without reserving or updating.
Migration cannot copy at word 5; its copy requires closed with zero accesses,
word 1. The controller attempts the copy only after the outer invocation returns.

| Policy | Word seen by nested helper | Nested access | Outer release | Result |
|---|---|---|---|---|
| No migration | 4 | Reserves 4 to 8, releases 8 to 4 | 4 to 0 | Both updates |
| Reacquire after close | 5 | Closed tag rejects with 16 | 5 to 1 | First update only |
| Use outer access | 5 | Uses outer field address, adds no reservation | 5 to 1 | Both updates |
| Return before close | 4 | Reserves 4 to 8, releases 8 to 4 | 4 to 0; later close 0 to 1 | Both updates |

The acquired helper checks current admission and therefore rejects after
closure. Its outer call has already changed the counter; no rollback is
performed. The helper using outer access instead updates through the field
address supplied by its caller, while that caller still owns its reservation.
This pointer never escapes the direct call, and the caller releases only after
helper return. Closure remains in effect throughout: an independent late
writer rejects under all migrated policies. Once the outer call returns,
migration swaps counter and marker using atomic word loads and stores and
publishes ready=2. The swap is two stores, not an atomic pair. A fresh
READ/WRITE/READ then uses the published layout.

Trial 0 starts at counter 100 / marker 1000. Outer +1 returns its first update
101 internally; nested +3 should return 104. The unchanged outer return is 104,
following biased read 118, fresh write +5 returns 109, and final read 123.
Final counter 109, marker 1000, sum 314 and update count 3 all match under the
outer-access and return-first controls. Nested reacquisition returns 16 and
leaves counter 101; the following read is 115, fresh write 106, final read 120,
sum 207 and update count 2. The first update remains visible under every policy.
Every field address stays within the live record's bounds.

`extract.py` independently derives every field of [128 final cases](cases.csv),
[1,408 shared snapshots](stages.csv) and [256 actor reports](reports.csv),
compares native/JIT exactly and checks logical values against the actual
unchanged cohort. It also compares every first native case, state and report
with the repeated native run. [Summary](summary.csv) distinguishes expected
nested/late rejection from unexpected errors. Each final guest executes
464 entries: 64 outer calls, 112 ordinary write attempts (48 reject), 128 reads,
48 closures, 48 copies and 64 diagnostic releases. The 64 direct helper calls
make 48 updates, 32 independent reservations, 16 uses of outer access and
16 expected rejections. Outer, helper and fresh writer reservations total
160 successes and 160 releases. All 64 held outer calls return. The source
EAGAIN=11 path is unexercised. Source rejection 16 is recorded separately from
the TC return of zero and successful test-run syscalls.

The controller initializes state only before entry; compiled code performs
all later shared writes. Native shared words use atomics. CPU 1 and CPU 2 have
separate reports read after actual invocation return; the held report is read
only after join. Shared states are sampled at stable controlled boundaries.
Actual invocation completion is distinct from the hold's done flag. Stock
`bpf_loop` uses a stack context for a finite diagnostic hold; this establishes
no production wait bound or source-work truncation.

All [64 final admissions](admission.csv) load 363 BPF instructions and 1,977
JIT bytes in four functions, matching actual queried lengths and saved bytes.
Verification processes 2,814 instructions with 183 total and 241 peak states,
at the unchanged 1,000,000 work limit. Complete level-two logs are 1,407,219
bytes each; the inherited 16 MiB diagnostic buffer does not saturate. Both
native runs, the final compiled guest and first independent extraction succeed.

A closure that correctly excludes fresh callers can still change an in-flight
call's behavior if every helper is treated as fresh admission. Using the outer
call's still-live field address protects this measured boundary without another
reservation. It establishes no transferable permit or general lifetime proof.
Only one nested call, one object and one closure are measured. Nested recursion,
exported references, source locks/RCU, automatic lowering, relative performance,
general quiescence and code retirement remain open. Existing migration and
pointer-mask lessons are extended; no product or verifier rule is added.
