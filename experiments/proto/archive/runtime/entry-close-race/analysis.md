# An earlier open-gate read can succeed after reopening

The [previous compiled gate prototype](../compiled-entry-drain/README.md)
held a caller after permit acquisition. This one pauses after reading an open
gate but before its compare/exchange. It tests the earlier admission boundary
and reopening, rather than repeating the drain of an admitted caller.

Raw `results/proto-entry-close-race-20261011-01/` contains the first and only
build attempt and two successful KVM boots, native and compiled separately.
Each uses four CPUs, 1 GiB, QEMU 8.2.2 and `-enable-kvm -cpu host`. The image
reports Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0 / GNU ld 2.42.
Clang 18.1.3 compiles the C++ BPF fixture at `-O2 -g -target bpf -mcpu=v3`;
the controller uses libbpf's C API. The existing image contains project
services; this test uses stock verifier, JIT and replacement behavior. No
verifier analysis, work limit, image, JIT or kernel source was changed.

The 144-byte map contains results, counters and a 64-bit gate word. Its high
bit closes entry; low bits count permits. CPU 0 atomically reads zero, checks
the open bit and capacity, initializes four volatile local words and pauses
in a test kfunc. The saved comparison remains zero. The permit has not been
acquired: snapshots show active count, admitted count, helper count and
compare/exchange count all zero. CPU 2 performs gate operations through the
compiled entry. The carrier holds no lock excluding concurrent execution,
and leaves IRQs enabled for stock instruction patching.

There are sixteen trials per schedule. In both closure schedules the controller
closes the gate, observes count zero and successfully attaches candidate A
and B, each a real global-helper replacement verified before the paused entry
started. One schedule keeps the gate closed until that waiting attempt returns;
the other reopens it before releasing the attempt. The unchanged-open control
attaches neither candidate. The native boot selects the same helpers using
Linux static calls; its BPF attachment fields are blank. All code/map objects
stay resident through the trial.

| Waiting caller, 16 trials per guest | Unchanged open | Kept closed | Closed then reopened |
|---|---|---|---|
| Saved gate read | 0 | 0 | 0 |
| Compare/exchange observes | 0 | Closed bit | 0 |
| Permit acquired | 16 | 0 | 16 |
| Helpers executed | Original / original | Neither | New / new |
| State increments before fresh call | 0 / 0 | 0 / 0 | 1 / 1 |

Keeping the gate closed denies all waiting callers at compare/exchange rather
than the initial closed-bit test. None runs a helper. Reopening restores zero,
so the earlier comparison succeeds in every case and both helpers are new.
Every trial then makes a fresh entry after any remaining closure is lifted;
it uses original/original in the control and new/new in both publication
schedules. Each guest has 96 entry attempts, 80 completed bodies / 160 helper
calls and 16 expected compare/exchange denials. All 96 case rows and 448 stage
rows match between guests. Full seed-derived results, state totals, invocation
counts and local words pass. Final gate words, open errors, local errors and
pause timeouts are zero. The compiled base reports zero recursion misses;
neither guest's kernel log reports a warning, BUG, Oops or lockup.

All 97 loads pass stock admission: one base and two fresh candidates per trial,
including the unattached controls. The base processes 210 instructions with
16 total/peak states and loads 159 BPF instructions / 833 JIT bytes / four
functions. Each of the 96 candidates processes 14 and loads 16 / 87 / one,
with zero total/peak states. Every verifier log retains the unchanged
1,000,000 work limit. The loaded JIT disassembly retains locked gate operations.
The 64 candidate links used by the two publication schedules attach and close
successfully; the 32 candidate objects in unchanged-open controls are admitted
and inspected but never attached or executed.

The observed word sequence zero → closed → zero explains the successful
earlier comparison after reopening. This gate records current permission and
permit count, not a publication generation. That is not an observed corruption:
the waiting caller acquires its permit in the reopened interval and then uses
only new helper bindings. It caches no old layout-dependent state or reference
before acquisition. Zero active permits also does not mean this stable entry
prelude has returned; it remained on CPU 0's stack while helpers were replaced.
This test never retires that prelude or its map.

The schedule is forced at one precise boundary. Arbitrary races, multiple
competing acquirers, cached old state, nested/delegated calls, sleeping/NMI
entry, migration and code retirement remain unmeasured. The gate adds atomic
accounting, and native pause/publication machinery remain; no entirely compiled
runtime, zero-cost ordinary-call or latency claim follows.

`extract.py` checks cases, stages, binding results and admissions separately.
In committed case CSVs, `waiting_` labels the earlier attempt; blank helper
generations mean no helper ran. Raw unsigned-all-ones generation sentinels are
retained. Compressed commands, source snapshots, objects, LLVM IR/disassembly,
resident translated/JIT bytes, verifier logs and guest output remain in the
named raw directory. Temporary build/guest trees may be removed only after
the analysis and CSVs are pushed.
