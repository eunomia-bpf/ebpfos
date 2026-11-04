# Compiled closure excludes late calls; existing calls still need to finish

The [previous publication test](../two-helper-publication/README.md) withheld
entries in the controller. This prototype places the entry decision, closed
bit, active count and release in admitted C++ BPF code, and executes actual
late entries on another CPU. The earlier [native gate](../../../../../archive/experiments/proto/archive/runtime/quiescent-entry-gate/README.md)
used condition variables; it did not execute this stock-JIT gate or replace
compiled helper bindings.

Measured raw is `results/proto-compiled-entry-drain-20261011-03/`: separate
native and compiled KVM boots, four CPUs and 1 GiB each. Linux reports
`7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0 / GNU ld 2.42. Clang 18.1.3
compiles the C++ BPF fixture with `-O2 -g -target bpf -mcpu=v3`; the controller
uses libbpf's C API. QEMU 8.2.2 uses `-enable-kvm -cpu host`. This existing
image contains project services; these programs use stock verifier, JIT and
replacement behavior. No image, verifier, JIT or budget changes were made.

The 120-byte shared map contains results, state counters and one 64-bit gate
word. Its high bit closes entries; the remaining bits count active calls.
An entry reads that word atomically and tries one compare/exchange to increment
the count if open. Closed or contended entries return without running the
body; this is an explicit nonblocking test interface. Capacity is eight, though
only one admitted body is held here. Closure atomically sets the closed bit,
and body return decrements the count without clearing that bit. Reopening
requires the word to contain only the closed bit. The loaded JIT disassembly
retains locked OR, compare/exchange and add operations. Compiler and loaded
machine outputs are both saved; the atomic gate is not a native substitute.

CPU 0 enters, acquires its permit, initializes four volatile local words and
pauses in a test kfunc before either helper. CPU 2 closes the gate through the
compiled entry and observes the closed bit with active count one. CPU 1 makes
16 denied attempts. In the drain control, CPU 2 releases and joins the caller
before publication, and observes count zero. In the closure-only case it leaves
the caller held with count one. It then attaches candidate A and attempts B;
all 32 B attachments reject with `-EBUSY` because incumbent B is occupied.
All candidates passed verification before the held call started.

CPU 1 makes another 16 denied attempts during this partial publication. The
closure-only caller is then released and joined. After A's link is destroyed,
CPU 1 makes 16 more denied attempts before reopening. One restored original
call follows. A successful-publication control closes the gate with count zero,
removes incumbent B, attaches both candidates, reopens and executes new/new.
Objects stay loaded during the trial. Native Linux runs the same body/gate
with static-call version selection in another boot; its BPF attachment-error
column is blank, since it compares functionality rather than simulating a
stock attachment failure. The carrier holds no lock excluding these concurrent
entries. IRQs remain enabled for stock instruction patching.

| Observation per guest | Close only, 16 trials | Close and drain, 16 trials |
|---|---:|---:|
| Active count before publication | 1 in every trial | 0 in every trial |
| Late attempts denied | 768 | 768 |
| Already admitted caller uses new A / original B | 16 | 0 |
| Already admitted caller uses original / original | 0 | 16 |
| New A state increments retained through rollback | 16 | 0 |
| Reopened original and successful new calls | 16 each | 16 each |

All 64 case rows and 576 stage rows match between guests after excluding the
actual BPF-only attachment-error field. Per guest there are 1,632 call-entry
attempts: 1,536 denied and 96 completed calls executing 192 helpers. Full
seed-derived results, cumulative state/counts and local words pass. Every
closed-stage snapshot accounts for all late attempts, with no late helper
execution. Final active counts, contention counts, open errors and pause
timeouts are zero. The compiled base reports zero recursion misses. Neither
guest's kernel log reports a warning, BUG, Oops or lockup.

All 97 stock loads pass. The base processes 192 instructions with 15 total/peak
states and loads 145 BPF instructions / 761 JIT bytes / four functions. Each
of 64 candidates processes 14 and loads 16 / 87 / one; each of 32 incumbents
processes 11 and loads 13 / 75 / one. Every verifier log retains the unchanged
1,000,000 work limit. Candidate/incumbent total and peak states are zero.

Earlier raw `results/proto-compiled-entry-drain-20261011-01/` stopped at a
carrier build error: `GATE_CALL` already names an x86 descriptor enumerator.
Attempt `-02/` stopped at one reference missed by the rename. Neither ran
BPF admission or KVM. Commands, failures and source snapshots remain compressed.
A host controller syntax/format check recorded in `-02/` passed before the
third full attempt, which built and ran both guests successfully.

This result establishes a finite compiled gate/held-caller schedule around a
real attachment failure. It does not force the race between the initial gate
read and permit acquisition, or exercise open-entry contention, nested calls,
delegated work, sleeping/NMI entries or multiple active bodies. Native pause
and stock publication syscalls remain test machinery; this is not an entirely
compiled runtime. Per-entry atomic accounting does not meet the zero-cost
ordinary-call target. No performance, general quiescence, migration or code
retirement claim follows.

`extract.py` preserves cases, stages, admissions and all attempts separately.
Raw commands, sources, objects, LLVM IR/disassembly, loaded translated/JIT
bytes, function lengths, verifier logs and guest/controller output remain in
the named directories. Temporary build/guest trees may be removed only after
this analysis and CSVs are pushed.
