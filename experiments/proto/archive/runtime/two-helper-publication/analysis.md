# Separate helper bindings do not roll back together

The earlier [active helper replacement](../../../../../archive/experiments/proto/archive/runtime/active-helper-rebind/README.md)
measured one binding changing between two calls. This prototype instead tests
a failed publication across two distinct global helpers, after all candidates
have passed verification. It measures the surviving binding and state effects,
not code retirement or migration.

Raw `results/proto-two-helper-publication-20261011-01/` records the first and
only attempted build and two separate KVM boots, both successful. Each boot
uses four CPUs, 1 GiB, QEMU 8.2.2 and `-enable-kvm -cpu host`. The image reports
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0 / GNU ld 2.42. Clang
18.1.3 compiles the C++ BPF fixtures at `-O2 -g -target bpf -mcpu=v3`; the C++
controller uses libbpf's C API. The existing image includes project services;
the programs here use ordinary stock verifier, JIT and replacement behavior.
No verifier analysis, work limit, JIT, image or kernel source was changed.

The test-only native module supplies a raw trace entry and a separate Linux
static-call comparison. CPU 0 executes a caller with four checked volatile
local words. Original A and B record version zero. Candidate A and B record
version one and increment distinct counters in the same 56-byte shared map.
Their scalar returns are zero, preserving the enclosing raw-tracepoint return
contract learned by the earlier prototype. Each helper has its own real global
subprogram and replacement attachment; these are not tags in native code.

For each of 32 trials, the controller loads both candidates and an
original-version B extension, records admission and loaded machine code, then
attaches that incumbent to B. After a baseline call it attaches candidate A
successfully and attempts candidate B. Every B attempt returns `-EBUSY`.
Sixteen trials invoke the caller at this point. Sixteen controls withhold that
entry. The controller destroys A's link and calls again, removes incumbent B,
successfully attaches both candidates and calls, then destroys both links and
makes a final original-version call. Objects remain loaded until the trial ends.
Native static calls select the same versions at each observed phase in another
boot. Native attachment-result columns are blank: its comparison measures
functional behavior, not a second implementation of BPF's rejection mechanism.

| Phase | Helpers used | New A / B counters, call during partial | New A / B counters, entries withheld |
|---|---|---:|---:|
| Baseline | Original / original | 0 / 0 | 0 / 0 |
| Second attachment rejected | New / original | 1 / 0 | No call |
| A binding restored | Original / original | 1 / 0 | 0 / 0 |
| Both candidates attached | New / new | 2 / 1 | 1 / 1 |
| Both bindings restored | Original / original | 2 / 1 | 1 / 1 |

All sixteen trials of each schedule follow this table in both guests. Every
full seed-derived 64-bit result, cumulative call count, helper count and local
word check passes. Each guest executes 80 calls under the partial-call schedule
and 64 under the withheld-entry schedule: 144 enclosing calls and 288 helper
calls, with zero failures. The compiled base reports zero recursion misses. The 32
expected `-EBUSY` messages remain in the raw controller log. Both guests'
kernel logs contain no warning, BUG, Oops or lockup.

All 97 loads pass stock admission. The base processes 77 instructions with
five total/peak states and loads 71 BPF instructions / 388 JIT bytes / four
functions. Each of the 64 candidates processes 14 instructions and loads
16 / 87 / one. Each of the 32 incumbents processes 11 and loads 13 / 75 / one.
Every log retains the unchanged 1,000,000 work limit; candidate/incumbent
total and peak states are zero. Successful candidate reattachments use an
explicit target FD and function name. Admission precedes publication; B's
rejection is an attachment failure, not a verifier rejection.

Source explanation: the image's `__bpf_trampoline_link_prog` rejects an
occupied extension target with `-EBUSY`. This is an individual binding
operation. The measured earlier A link remains live until explicitly destroyed.
The state counter is a compiled helper's ordinary store, so link destruction
has no inverse for it. These observations support the runtime's need to keep
entries excluded through a complete multi-export publication or recovery;
admission alone does not supply that exclusion.

The controller creates the interval deliberately, with no caller racing an
individual text patch. Withholding calls is a bounded control, not a compiled
entry gate. No general SMP/NMI/sleeping-call drain, atomic group attachment,
effect compensation, backing-page reclamation, layout migration or replacement
of the runtime itself is demonstrated. No cost or latency claim is made.

`extract.py` checks all 288 functional rows and 64 binding rows, compares the
native/compiled functional columns, retains the 97 separate admissions and
distinguishes native blank attachment fields from actual compiled results.
Compressed commands, source snapshots, objects, LLVM IR/disassembly, resident
translated/JIT bytes, function lengths, verifier logs and guest/controller
output remain in the raw directory. Temporary build/guest trees may be removed
only after this analysis and its extracts are pushed.
