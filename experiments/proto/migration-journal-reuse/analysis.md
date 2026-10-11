# The old cleanup cleared the next migration's flag

[Undo ownership](../migration-undo-ownership/README.md) measured two recovery
calls consuming the same saved value. This prototype keeps exclusive ownership
of each inverse store and measures later journal reuse. The first undo has
already restored the object before its hold. Only its last validity clear
remains pending in the failing policy. There is no deletion, key reuse, saved
identity comparison or restarted forward prefix.

`results/proto-migration-journal-reuse-20261011-01/` is the only attempt.
Builds, separate native/JIT KVM guests and first independent extraction succeed.
[Attempts](attempts.csv) accounts for both executions. Compressed raw retains
executed sources, command/build logs, native/object/loaded-JIT disassembly,
guest serial and archives, cases, shared snapshots, actor reports, admissions,
loaded bytes, map/BTF records and kernel/CPU identities. No primary execution
evidence is deleted.

Both launches reuse `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`:
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 SMP PREEMPT_DYNAMIC, built October 3
with GCC 13.3.0 and GNU ld 2.42. Both record image SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
The test image contains project services; these ordinary TC programs use stock
map, atomic, loop-helper, verifier and JIT paths. Clang 18.1.3 compiles native
and BPF C at `-O2`; BPF uses `-target bpf -mcpu=v3 -g`. The static C++ controller
uses libbpf's C API. QEMU 8.2.2 uses actual KVM, `-cpu host -smp 4 -m 1024`.
The compiled guest marks TSC unstable during boot; neither guest records a
WARNING, BUG or Oops. Diagnostic hold timeouts are zero. No timing claim is
made, and no canonical IR, BTF or image is copied.

Compiled mode uses ARRAY maps: one 40-byte counter/marker/sum/calls/version
record, one 24-byte saved-counter/validity/phase journal, one 32-byte hold
record and two 200-byte actor reports. Native mode uses local records and the
same C field bodies in a separate Linux guest. [Maps](maps.csv) and
[37 BTF fields](layouts.csv) match all 64 loads. This explicit compiler/runtime
fixture is not automatically generated Linux migration or an implemented
compiled kernel runtime. No product or kernel source changes.

After the original write, CLAIM changes original=0 to busy=1. PREFIX saves
the counter and marks it valid, reserves the field store, replaces the counter
with its marker, publishes stores-done=6 and returns injected EIO=5. ABORT
atomically reserves aborting=5, reads the saved value and restores the counter.
It clears phase to not-started=0. With early reopening it then reopens
original=0 and holds before clearing saved-valid. With cleanup first, it
clears saved-valid before reopening and holding; no object or journal write
remains after that hold. Both have completed the first inverse field store.

During either hold, CPU 1 reads and writes through the original layout, then
claims busy for another migration. The second PREFIX uses phase=0, saves the
updated counter, sets saved-valid=1, overwrites the counter and returns 5 with
phase=6. RELEASE lets the first undo finish. Its pending clear under early
reopening writes zero to the second migration's flag. Cleanup first leaves
that new flag intact. In the return-before-reuse policy the first undo uses
early reopening, but its actual return precedes normal access and the second
migration, so its clear completes before journal reuse. The original-access
cohort supplies the same two normal writes and reads without either migration.

| Policy | Journal when second migration returns | After first undo returns | Second recovery |
|---|---|---|---|
| Reopen before validity clear | Updated counter saved, valid=1, phase=6 | New valid flag becomes 0 | Skips restoration; counter remains marker |
| Clear before reopening | Updated counter saved, valid=1, phase=6 | New flag remains 1 | Restores updated counter |
| Return before reuse | First cleanup already finished | Second migration follows | Restores updated counter |

Trial 0 starts with counter 100 and marker 1000. Write +1 returns 101. The
first migration saves 101, overwrites it and returns 5; first undo restores
101 and reopens access. Read with bias 14 returns 115, and write +3 returns
104. The second migration saves 104 and sets valid=1 before overwriting the
counter with 1000. In early reopening, the first undo's return clears that
new flag. Second undo reserves phase=6, reads saved counter 104 but valid=0,
skips the inverse store and reopens original=0. Final read is 1014 instead
of the original-access 118. Sum remains 205 and calls remains 2. Both controls
restore 104 and finish with read 118. Every migrated case ends with tag=0,
phase=0 and saved-valid=0; those fields alone miss the failure.

`extract.py` independently derives every field of all 128 cases, 1,536 shared
snapshots and 256 actor reports from inputs and ordered boundaries. Native/JIT
compare exactly, and each policy compares with the actual original-access
cohort. [Summary](summary.csv) records 16 new flags cleared by old cleanup per
guest and 16 skipped second inverse stores. Both verdicts report 592 entries:
128 writes, 128 reads, 96 claims, 96 returning failed prefixes, 96 aborts and
48 releases. Of those aborts, 80 apply valid undo and 16 skip restoration.
All 48 held first undos finish with zero diagnostic timeouts, unexpected
execution errors or recursion misses. All 96 deliberately failed prefixes
return source EIO=5; TC returns and test-run syscalls still succeed. All 96
aborts return the previous busy tag 1, including the 16 that skip restoration.

The controller reads the first actor's report only after joining its return.
Native shared words and snapshots are atomic; per-actor reports are separate.
The host initializes maps only before entry. Admitted code performs every
migration, recovery, validity clear and release store. The stack callback
context carries the hold-map pointer and stage threshold for stock `bpf_loop`.
The finite diagnostic hold is not a production wait or loop-termination proof.

All [64 admissions](admission.csv) report 280 loaded BPF instructions and
1,544 JIT bytes in two functions. Loaded lengths match kernel queries.
Verification processes 2,275 instructions with 158 total and 217 peak states
at the unchanged 1,000,000 work limit. Memory admission preserves the source
ordering, including the journal corruption deliberately demonstrated here.

Moving validity cleanup before reopening costs no additional journal storage
in this fixture and allows reuse before the old call returns. Waiting for
actual return is the other measured ordering control. No relative performance,
owner-death recovery, arbitrary epoch reuse, simultaneous normal writers,
automatic recovery generation, code retirement or latency bound is measured.
The finding extends the existing recovery lesson: its no-remaining-writes
boundary includes journal fields as well as the restored object's fields.
