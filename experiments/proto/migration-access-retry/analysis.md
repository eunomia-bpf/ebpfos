# The retry owned the new version but used an old field offset

[Active-access migration](../migration-active-access/README.md) reserved an
ordinary writer before its hold and made the competing migration claim fail.
Its open acquisition boundary is tested here: the writer holds before its
reservation, so migration wins. Both retry policies then reserve the current
layout successfully. Only their handling of the earlier field selection differs.

`results/proto-migration-access-retry-20261011-01/` is the only attempt.
Builds, separate native/JIT KVM guests and the first independent extraction
succeed. [Attempts](attempts.csv) accounts for both executions. Compressed raw
retains executed sources, build commands, native/BPF/loaded-JIT disassembly,
guest serial and archive, kernel/CPU identities, cases, shared snapshots,
actor reports, map/BTF metadata, complete stock logs and actual loaded bytes.
Primary evidence is retained; only disposable build and guest work is removed
after publication.

Both boots reuse `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`:
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 SMP PREEMPT_DYNAMIC, built October 3
with GCC 13.3.0 and GNU ld 2.42. The test image contains project services;
the ordinary TC fixture uses stock map, atomic, loop-helper, verifier and JIT
paths. Clang 18.1.3 compiles the same C bodies natively and for BPF at `-O2`,
with `-target bpf -mcpu=v3 -g` for BPF. The static C++ controller uses libbpf's
C API. QEMU 8.2.2 runs KVM with `-cpu host -smp 4 -m 1024`. The compiled boot
marks TSC unstable due to inter-CPU skew; neither guest records WARNING, BUG
or Oops. No timing claim is made. No canonical IR, BTF or image is copied.

Compiled mode uses ARRAY maps: a 40-byte counter/marker/sum/calls/version
record, a 32-byte hold record and two 216-byte actor reports. [Maps](maps.csv)
and all [36 BTF fields](layouts.csv) match every load. Native mode uses local
records in a separate Linux guest. This explicit scalar protocol fixture is
not automatically generated Linux migration or a compiled replacement runtime.
One admitted entry selects a field from the record's scalar version; code
bindings are not replaced in this experiment.

Version 0 means original, 1 busy, 2 ready; active bit 4 reserves one accessor.
CPU 2 begins WRITE, reads 0 and selects counter offset 0 before its hold.
CPU 1 claims 0 to 1, swaps the counter and marker using atomic word loads and
stores, then publishes 2. The swap is two stores, not an atomic pair; the
writer remains held throughout both stores. CPU 2 resumes, and its first
reservation CAS expecting 0 observes 2 and fails. Both policies read current
version 2 and retry CAS 2 to 6 successfully, owning access to the ready layout.

The saved-layout policy keeps its prior offset 0, so fetch/add now increments
the marker. The current-layout policy selects offset 8 from its newly reserved
version 2 and increments the counter. Both add the returned new value to sum,
increment calls and release their reservation back to ready=2. Following
READ/WRITE/READ run only after the held writer returns. The following writer
also reserves its actual version before updating, under every policy.

| Policy | First CAS | Retry CAS | Version selecting the field | Incremented field |
|---|---|---|---|---|
| No migration | 0 to 4 succeeds | None | Original 0, offset 0 | Counter |
| Retry saved layout | Expects 0, observes 2 | 2 to 6 succeeds | Original 0, offset 0 | Migrated marker |
| Retry current layout | Expects 0, observes 2 | 2 to 6 succeeds | Ready 2, offset 8 | Counter |

Trial 0 starts at counter 100 / marker 1000. Without migration, writer +1
returns 101; read with bias 14 returns 115; write +3 returns 104 and final
read returns 118. Final marker is 1000 and sum 205. Retaining the old offset
after retry instead returns 1001, reads 114, writes 103 and finally reads 117;
marker is 1001 and sum 1104. Selecting offset 8 again restores all original
observations. Both migrated policies finish at version 2, calls 2, successful
retry and released access. Those completion fields do not detect the wrong
field identity. Every address remains within the live record's bounds.

`extract.py` independently derives every field of [96 cases](cases.csv),
[768 shared snapshots](stages.csv) and [192 actor reports](reports.csv),
compares native/JIT exactly and compares logical values/returns against the
actual unchanged cohort. [Summary](summary.csv) records 16 wrong first-write
returns, following reads, final counters, markers and sums per guest. All
16 current-layout controls preserve the full history. Each guest executes
304 source entries: 96 writes, 96 reads, 32 migration claims, 32 copies and
48 releases. Normal writes make 96 first access claims (32 fail), 32 retries,
96 successful reservations and 96 access releases. All 48 held writers
complete with zero timeouts, unexpected errors or recursion misses. No source
EAGAIN=11 or EBUSY=16 path is exercised; a failed CAS is an internal observation
before successful retry. TC returns and all test-run syscalls succeed.

The controller initializes state only before entry; compiled code performs
all later shared writes. Native shared words use atomic accesses. CPU 1 and
CPU 2 have separate reports; the held report is read only after join. Shared
snapshots occur at stable controlled boundaries, and actual invocation
completion is recorded separately from the diagnostic hold's done flag.

All [48 admissions](admission.csv) load 286 BPF instructions and 1,495 JIT
bytes in two functions, matching actual queried lengths and saved bytes.
Verification processes 3,090 instructions with 188 total and 239 peak states,
at the unchanged 1,000,000 work limit. Each complete level-two log has
1,502,977 bytes; the inherited 16 MiB diagnostic buffer does not saturate.
Stock `bpf_loop` uses a stack context for the finite hold; this establishes
no production wait bound or source-work truncation.

A successful retry must keep its layout interpretation consistent with the
version it owns. Here selecting the field again needs no extra shared storage,
but adds source selection work to the retry path. Only one accessor, one
migration and one retry are measured. Multiple simultaneous readers/writers,
repeated failures, version reuse, source locks/RCU, automatic lowering,
relative performance and general code retirement remain open. The existing
migration lesson is extended; no product or verifier rule is added.
