# Recovery after the last object store

[Cancellation check window](../migration-cancel-check-window/README.md) found
that abort could occur after a matching generation comparison but before its
field store. This prototype replaces that comparison with explicit store
ownership and measures a different boundary: the object writes have finished,
but the same invocation has not returned. It changes no product code.

`results/proto-migration-store-ownership-20261011-01/` is the only build/guest
attempt. Both builds and separate native/JIT KVM guests succeeded. The first
host extraction passed the cases, snapshots, actor reports and admissions,
then failed on inherited totals of 256 map records and 43 fields per program.
The actual 48 loads have 192 map records and 37 fields each. Correcting those
report constants made extraction succeed without changing or rerunning either
guest. Raw retains `extract-first.py.gz`, `extract-first.log.gz` and the
corrected extraction. [Attempts](attempts.csv) records the failure separately
from the two successful executions. Raw also retains executed sources,
command/build logs, native/object/loaded-JIT disassembly, guest serial and
archives, admissions, loaded bytes, maps/BTF records and kernel/CPU identities.
No primary execution evidence is deleted.

Both launches reuse `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`:
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 SMP PREEMPT_DYNAMIC, built October 3
with GCC 13.3.0 and GNU ld 2.42. Both record image SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
The image contains project services; these ordinary TC programs use stock map,
atomic, loop-helper, verifier and JIT paths. Clang 18.1.3 compiles the native
and BPF C bodies at `-O2`; BPF uses `-target bpf -mcpu=v3 -g`. The static C++
controller uses libbpf's C API. QEMU 8.2.2 uses KVM, `-cpu host -smp 4 -m 1024`.
No canonical IR, BTF or image is copied. Both guests log clocksource-watchdog
remote-CPU read timeouts during boot; neither records a WARNING, BUG or Oops.
These notices are separate from the zero diagnostic hold timeouts. No timing
claim is made.

Compiled mode uses ARRAY maps: one 40-byte counter/marker/sum/calls/version
record, one 24-byte saved-counter/validity/phase journal, one 32-byte hold
record and two 200-byte reports. Native mode uses local records and the same
C field bodies in a separate Linux guest. [Map metadata](maps.csv) and
[37 BTF fields](layouts.csv) match all 48 loads. This is an explicit
compiler/runtime protocol fixture, not automatically generated Linux migration
or an implemented compiled kernel runtime.

CLAIM changes original=0 to busy=1. PREFIX reserves preparing=2, saves the
counter and sets saved-valid=1, publishes copying=3, then atomically reserves
writing=4 before its store. The first hold retains that ownership. ABORT can
reserve aborting=5 only from stores-done=6; at writing=4 it returns EBUSY=16
without applying undo. READ and WRITE see busy and return the diagnostic
sentinel zero without normal access. RELEASE(1) allows the prefix to write
the marker into the counter, publish stores-done=6 and enter the second hold.
After this publication, the prefix has no further state or journal writes;
it only waits, marks diagnostic completion and returns injected EIO=5.

During the second hold, the early policy reserves aborting=5, restores the
valid counter, clears validity and phase, and finally reopens original=0.
A read and write then finish before RELEASE(2) lets the original invocation
return. The return-first control instead releases and joins that invocation
before undo and normal access. Both observe the same two diagnostic holds.
The original-access cohort performs the same two normal writes and reads
without migration. Each source error is recorded separately from the TC
return and the test-run syscall result.

| Boundary | Early recovery | Return-first control |
|---|---|---|
| Pending store owned, original invocation active | Abort returns 16; access defers | Same |
| All object stores finished, original invocation active | Undo, read and write finish | Retains busy |
| Original invocation returns 5 | Updated counter remains intact | Undo, read and write follow |

Trial 0 starts with counter 100 and marker 1000. The original write +1 returns
101. At the first hold, abort returns 16, counter remains 101 and phase remains
writing=4; attempted read/write both return zero. At the second hold, counter
is 1000 and phase is stores-done=6. Early undo restores 101; read with bias 14
returns 115 and write +3 returns 104, while caller_done remains zero. The
original invocation later returns 5 without changing 104. Final read returns
118, marker remains 1000, sum is 205 and calls is 2. Both the return-first and
actual original-access cohorts finish at the same values.

`extract.py` independently derives every field of 96 cases, 1,152 snapshots
and 192 actor reports from the inputs and ordered boundaries. It compares
native/JIT exactly and every policy with the actual original-access cohort.
Per guest, [summary](summary.csv) records 32 aborts deferred while writing is
owned, 32 successful undos, and 16 undos and following writes completed before
invocation return. Both verdicts report 448 entries: 128 WRITE attempts
(96 applied, 32 deferred), 128 READ entries (32 deferred), 32 claims, 32
prefixes, 64 abort attempts and 64 releases. All 32 prefixes return injected
5, with 64 hold stages, zero timeouts, zero unexpected execution errors and
zero recursion misses.

All [48 admissions](admission.csv) report 308 loaded BPF instructions and
1,685 JIT bytes in two functions. Loaded lengths match the kernel queries.
Verification processes 2,566 instructions with 156 total and 220 peak states
at the unchanged 1,000,000 work limit. The two holds use a stack callback
context containing the hold-map pointer and stage threshold, as required by
the stock helper's callback interface. The bounded holds are diagnostics;
they establish no production wait bound or whole-image result.

The source phase transitions exclude undo throughout the owned store and
permit it only after all state and journal writes finish. Compared with the
previous generation fixture, the journal drops the generation word and gains
explicit ownership states; abort defers until the owner reaches the measured
boundary. No relative performance was measured. Store completion permits
object recovery in this fixture, but the held invocation still needs its code
and diagnostic storage. General code retirement, simultaneous normal access,
phase reuse by another migration, repeated aborts, automatic lowering and
owner death while writing remain unmeasured. A stuck owner can leave abort
waiting forever; the experiment has no forced cancellation mechanism.
