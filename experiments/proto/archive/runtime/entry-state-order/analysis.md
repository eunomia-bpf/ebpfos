# New helper bindings can consume an earlier state sample

The [entry closure race](../entry-close-race/README.md) showed that reopening
restores an earlier gate comparison, but read no version-specific state
before acquisition. This experiment measures that remaining ordering question
with an actual scalar configuration input to both compiled helpers.

Raw `results/proto-entry-state-order-20261011-01/` contains one successful
build and two successful KVM boots, native and compiled separately. Each
uses four CPUs, 1 GiB, QEMU 8.2.2 and `-enable-kvm -cpu host`. Linux reports
`7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0 / GNU ld 2.42. Clang 18.1.3
compiles C++ BPF at `-O2 -g -target bpf -mcpu=v3`; the controller uses libbpf's
C API. The existing image contains project services, but this test uses
ordinary stock verifier, JIT and helper replacement behavior. No budget,
verifier analysis, image, JIT or kernel source was changed.

The 168-byte result map contains a closed-bit/permit-count word and scalar
configuration, initially `0x13579bdf`. A waiting entry on CPU 0 atomically reads
an open gate, initializes four checked volatile local words and pauses in a
test kfunc before compare/exchange. One source path samples configuration
before that pause; the other reads it only after successful permit acquisition.
The early sample remains live across the pause and becomes the actual argument
input after acquisition. Snapshots distinguish zero reads on the late path
from one early read. No permit, completed call or helper execution exists at
this boundary. The early-read store and read counter are diagnostic reporting.

CPU 2 either leaves everything unchanged, or closes the gate and observes
zero permits, stores `0x2468ace0` through the compiled entry, attaches candidate
A and B, then reopens the gate. The separate native boot makes the same scalar
store and uses Linux static calls for helper selection. IRQs stay enabled for
instruction patching; the carrier holds RCU and disables preemption around an
entry but has no lock excluding the manager's entry on another CPU. Its pause
uses release/acquire flags, with a recorded ten-second timeout bound.

Each helper records its version in the high 32 bits and the low 32 bits of
`seed XOR sampled_configuration` in the low bits. The second helper receives
`seed + 1` combined with the same sample. This gives separate observations of
helper version and consumed state. `cases.csv` retains both actual full
results and the results from using the current configuration. It does not
infer state consistency from a helper's version alone.

| Waiting calls, per guest | Trials | Helpers | Sample | Different from current-state result |
|---|---:|---|---|---:|
| Unchanged, read before permit | 16 | Original / original | Original | 0 |
| Unchanged, read after permit | 16 | Original / original | Original | 0 |
| Publish, read before permit | 16 | New / new | Original | 16 |
| Publish, read after permit | 16 | New / new | New | 0 |

Every waiting compare/exchange succeeds after release; the gate word is zero
again. In the early-read publication cases, the sample stays `0x13579bdf`
while the map's configuration is `0x2468ace0`. Both helpers are new, and both
results differ from using the current value. In the after-permit cases the
first state read occurs after acquisition and sees the new value. Every trial
then makes a fresh call with a new seed; all 64 fresh calls per guest use the
current state and bindings. Totals are 128 completed calls / 256 helper calls
per guest. All 128 case rows and 576 stage rows match between guests, including
full results, state, read counts, permit counts and invocation counts. All
local, count, open, timeout and controller errors are zero. The compiled base
reports zero recursion misses. Neither kernel log reports a warning, BUG,
Oops or lockup. The stale cases are measured outcomes, not native/BPF defects.

All 129 programs pass unchanged stock admission: one base and two fresh
candidates for each of 64 trials. The base loads 191 BPF instructions / 1,013
JIT bytes / four functions; the verifier processes 417 with 30 total/peak
states. Each candidate loads 16 instructions / 87 JIT bytes / one function;
it processes 14 with zero total/peak states. Logs retain the 1,000,000 work
limit, and loaded translated/JIT bytes and disassembly are retained. All 64
candidate links in the publication schedules attach and close successfully.
The other 64 candidate objects are inspected but never attached or executed.
Native binding-result columns are blank because that boot does not perform
BPF replacement.

Reopening admits the waiting caller to the current interval but leaves an
already read input unchanged. Changing only helper bindings therefore cannot
establish the design's whole-call version property when version-specific
inputs have been obtained outside the accounted interval. Moving this scalar
read after acquisition avoids this particular stale input. It relies here on
the manager publishing only while closed with zero permits and on no further
publication while the permitted call runs. This is a forced schedule, not a
proof for arbitrary concurrent readers or writers.

Configuration stays in one map with one unchanged BTF layout. There are no
object pointers, reclaimed objects, layout transforms, captured callbacks,
nested permits, sleeping/NMI entries or retirement. The stable entry prelude
and code remain resident throughout. No entirely compiled runtime, general
migration safety, zero-cost ordinary-call or latency claim follows.

`extract.py` checks all recorded state stages, actual binding results and
admissions, then compares the separate boots. Small CSVs are adjacent to this
analysis. Compressed source snapshots, commands, compiler output, objects,
LLVM IR, disassembly, loaded bytes, verifier logs and guest output remain in
the named raw directory. Only this run's temporary build/guest trees may be
removed after the reports and CSVs are pushed.
