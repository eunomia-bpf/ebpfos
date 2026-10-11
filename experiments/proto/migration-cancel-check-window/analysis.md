# The comparison passed before abort

[Active-owner abort](../migration-abort-active-owner/README.md) measured late
writes from a migrator with no cancellation branch. This prototype adds a
fresh generation comparison inside the same live compiled invocation and
holds on each side of that comparison. It asks whether the comparison itself
excludes a later write after undo; there is no key reuse or step re-entry.

`results/proto-migration-cancel-check-window-20261011-01/` is the only attempt.
Builds, separate native/JIT KVM guests and the first independent extraction
completed successfully. [Attempts](attempts.csv) accounts for both guests.
Raw retains executed sources, command/build logs, object/native/loaded-JIT
disassembly, guest serial/archives, cases, snapshots, actor reports, actual
admissions, loaded bytes, map/BTF records and kernel/CPU identities. No primary
execution evidence is deleted.

Both launches reuse `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`:
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 SMP PREEMPT_DYNAMIC, built October 3
with GCC 13.3.0 and GNU ld 2.42. Both record image SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This test image contains project services; these ordinary TC programs use
stock map, atomic, loop-helper, verifier and JIT paths. Clang 18.1.3 compiles
the native and BPF C bodies at `-O2`; BPF uses `-target bpf -mcpu=v3 -g`.
The static C++ controller uses libbpf's C API. QEMU 8.2.2 uses actual KVM,
`-cpu host -smp 4 -m 1024`. No canonical IR, BTF or image is copied. The
compiled guest records a clocksource-watchdog TSC instability notice; there
are no observed WARNING, BUG or Oops records. No timing claim is made.

Compiled mode uses ARRAY maps: one 40-byte counter/marker/sum/calls/version
record, one 32-byte saved-counter/validity/phase/generation journal, one
32-byte hold record and two 240-byte reports. Native mode uses local records
and the same C field bodies in a separate Linux guest. [Map metadata](maps.csv)
and [43 BTF fields](layouts.csv) match all 64 loads. This is an explicit
compiler/runtime protocol fixture, not an automatically generated Linux
migration or an implemented compiled kernel runtime.

After the original write returns, CLAIM changes version original=0 to busy=1.
PREFIX reserves copying=3, captures generation 1 and saves the counter with
saved-valid=1. The comparison atomically reads the generation again and returns
ECANCELED=125 without a layout store if it differs. Otherwise the prefix stores
the marker into the counter word and returns injected EIO=5. One source flag
holds before the comparison; the other holds after its matching branch.
Both holds remain inside the original invocation, using stock `bpf_loop` and
the already measured stack-context callback arrangement.

Early ABORT runs while the prefix holds. It increments generation to 2,
restores the valid counter, clears validity/phase and restores original=0.
A CPU-1 read and write finish before another compiled RELEASE invocation
resumes the prefix. In the return-first policy, release and the actual caller
return precede undo, read and write instead. The host initializes state and
generation only before entry; it never performs recovery by writing back a
live map value. Every field effect in compiled mode executes in the admitted
body. Native shared words are atomic and reports are separate by actor;
the controller reads the owner's report only after that owner returns.
Snapshots show caller_done=0 through both early aborts and normal writes.

| Policy | Generation observed by check | Resumed prefix | Final state |
|---|---|---|---|
| Hold after matching check | 1 equals owned 1 | Stores after abort, returns 5 | Completed update overwritten |
| Hold before check | 2 differs from owned 1 | Skips store, returns 125 | Matches unchanged history |
| Join before undo | 1 equals owned 1 | Stores while still busy, returns 5 | Later undo preserves history |

Trial 0 starts at counter 100, marker 1000 and generation 1. Write +1 returns
101. Early abort advances generation to 2 and restores 101. Read with bias 14
returns 115; write +3 returns 104. With the comparison already passed,
release permits the marker store: final counter=1000 and read=1014, despite
original tag=0, phase=0 and generation=2. With the check still pending,
release reaches the mismatch and skips that store: counter=104 and read=118.
The return-first control and actual unchanged cohort also finish at 104/118.
Every policy has sum=205 and calls=2; those fields miss the overwritten update.

`extract.py` derives every field of all 128 cases, 1,280 shared snapshots and
256 actor reports independently from the selected inputs and boundaries.
Native and JIT compare exactly, and each policy compares with the actual
unchanged cohort. Per guest, [summary](summary.csv) counts 16 matching checks
followed by a late store after abort, 16 cancelled stores and 16 correct
return-first controls. Both verdicts report 448 entries: 128 writes, 128 reads,
48 claims, 48 prefixes, 48 valid undos and 48 releases. Of those prefixes,
32 return 5 and 16 return 125. All 48 holds have zero timeouts; unexpected
execution errors and recursion misses are zero.

All [64 admissions](admission.csv) report 321 loaded BPF instructions and
1,867 JIT bytes in two functions, with loaded byte lengths matching kernel
queries. Verification processes 2,598 instructions with 159 total and 222
peak states at the unchanged 1,000,000 work limit. This is preserved source
behavior, including the deliberately inadequate cancellation protocol.

The fixture generation adds eight bytes and an atomic increment/read plus
a comparison branch to address the previously observed stale-owner write.
That branch protects only cancellation observed before the comparison. It
does not couple the subsequent store to abort. No generalized repair,
atomic ownership transfer, generation wrap/reuse, owner-death recovery,
repeated abort, automatic lowering, retirement or latency bound is measured.
