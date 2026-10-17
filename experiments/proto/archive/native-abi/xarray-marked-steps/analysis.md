# The XArray cursor was more than a forward index

Raw run: `results/proto-xarray-marked-steps-20261011/`. One successful native
KVM guest, four vCPUs / 1 GiB, uses the existing image in place at
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`. It reports Linux
7.1.8-00269-gb809cfaaf37b-dirty #63, GCC 13.3.0 / binutils 2.42. The guest
identity and actual image hash are in `guest.csv`. The module is built with
GCC against frozen native headers; host compilation and disassembly are
diagnostics. All traversal observations below come from the real guest.
No BPF program is loaded or executed, and this dirty native carrier is not
a stock admission test or a compiled-kernel execution.

## Why this question

The [earlier actual-core loop cuts](../../loops/core-verifier-loop-cuts/analysis.md)
identify `xas_find_marked` as the largest confirmed CORE body in the sampled
jump/infinite-loop clusters: 328 BPF slots. Moving its scalar arithmetic
into independently verified functions shrank its body to 273 slots but
retained an infinite-loop rejection. The missing question was the structural
progress and live traversal state, rather than arithmetic code size.

This prototype does not repeat that load or claim a new verdict. The selected
function in native revision `b809cfaaf37b` is byte-identical to that in
canonical source `2d3e88d9f`. The compressed original/native source and
selected canonical function are retained alongside the executed module source.
The compiler fixture manually follows this function and its local offset/index
helpers; it is not a product transformation or a complete canonical IR pass.

## Smallest controlled setup

Six private XArrays cover:

| Shape | Contents | Measured root levels |
|---|---|---:|
| Empty | No entries | 0 |
| Head value | Marked value at index 0, no node | 0 |
| Sparse | Ten values around 64/4096/262144 boundaries and at `1 << 40` | 7 |
| Dense | Values at indices 0 through 256 | 2 |
| Multi-index | Sparse layout with ranges 0–7, 64–127, 4096–4159 and 262144–262207 | 7 |
| Track free | Sparse values with free-slot tracking | 7 |

Inserted values use Linux's actual `xa_mk_value` encoding. Ordinary arrays mark
all inserted entries with mark 0 and alternating insertion positions with
mark 1. Track-free mark 0 retains the allocator's free-slot meaning; mark 1
marks the alternating entries. The multi-index fixture skips singleton writes
inside the ranges so their sibling slots remain intact.

Each shape crosses marks 0/1, starts
`0, 1, 7, 63, 64, 4095, 4096, 4097, 262144, 1 << 40`, maxima `start + 65`
and `ULONG_MAX`, and two initial cursor states. A restart cursor starts from
the root; a positioned cursor first calls actual Linux `xas_load`. Each of
these 480 queries runs with quanta 1/4/16, producing 1,440 cases.

The exported `xas_find_marked` runs on a copied initial `struct xa_state`.
An independently written source-style function follows the original while
loop, adding observations at initialization, loop visits, ascent, sibling
rewind, marked-slot movement, descent and completion. A separate noinline
bounded function uses one phase for initialization, then one phase per
original loop visit. It retains `advance` across calls and reports completion
separately from the entry value. It adds no source exit or visit cap.

Every case compares the exported function's result and **all bytes of the
final cursor** against both source-style and bounded functions. It also checks
the source-style and bounded event arrays byte for byte; records are initialized
before comparison, including padding. These observations include actual private
node addresses, indices, offsets, the advance flag and event kind. The arrays
are compared inside the guest; the CSV retains event counts and comparison
verdicts, not the entire arrays. There are at most 40 events in the measured
walks, below the 256-record diagnostic capacity.

All calls occur with preemption disabled inside one RCU read scope. The
private arrays are not modified during a search and remain allocated through
every comparison. Sampled CPU identity/preempt count stays unchanged across
bounded phases. Array construction/destruction occurs outside that scope;
module removal waits for native RCU callbacks. This does not test concurrent
mutation, dropping RCU/locks at a step boundary or arbitrary scheduler re-entry.

## Measurements

All 1,440 positive cases have zero unexpected failures. Source-style and
bounded event arrays match, both match Linux's result/full final state, and
sampled context checks pass. `cases.csv` contains every case; `matrix.csv`
groups the six shapes and three quanta. Key counts from `summary.csv`:

| Observation | Cases / count |
|---|---:|
| Pending returns | 1,647 |
| Maximum calls for one search | 20 |
| Maximum original loop visits for one search | 19 |
| First quantum pending, completed value non-NULL | 345 cases |
| Loop visits exceed root levels | 96 cases / 32 distinct queries |
| Sibling-index rewinds | 24 cases / 8 distinct queries |
| Equal-index ascent/descent transitions | 603 cases / 201 distinct queries |
| Reset-advance control differs from Linux | 320 cases |
| Reset-advance control unfinished at diagnostic deadline | 0 |

The longest sparse case starts positioned at 262144, searches mark 0 with
`ULONG_MAX`, and reaches index `1 << 40`. Its seven-level tree needs nineteen
original loop visits, including six ascents, six descents and eleven observed
equal-index transitions. Quantum 1 needs twenty calls: initialization plus
nineteen visits. This counterexample disproves a one-visit-per-level cap;
it does not establish a replacement numeric bound for all XArray states.

A restarted multi-index search starting at index 1 finds the range entry
whose head is index 0. Six descents keep the index unchanged, then the sibling
slot rewinds it to the range head. The final result and index 0 agree with
Linux. That behavior is valid range lookup, not backwards traversal corruption.
It defeats an assumption that every backedge strictly increases `xa_index`.

The negative control runs the same bounded function but resets `advance = true`
on every call beginning in the WALK phase. All controls finish; 320 have a
different result or final cursor. This flag begins false for root search,
can become false after ascent/marked-slot movement, and must remain false
while descending toward that candidate. Resetting it at an arbitrary call
boundary can skip the candidate. The correct copied cursor alone does not
carry that source local. Larger quanta encounter fewer intervening call
boundaries; their controls still differ for searches crossing those boundaries.
No wrong implementation is installed outside private test objects.

There are 120 track-free cases in which completed result NULL accompanies
a valid node cursor at a free slot. Therefore NULL alone distinguishes
neither completion from pending nor absence from the free-slot result/state.
The completed node-state totals are 609 BOUNDS, 84 RESTART, 741 actual nodes
and six direct-head states. These totals include the three quantum variants.
All module insertion/removal returns are zero; no captured warning,
Oops, BUG or watchdog message occurs. The usual out-of-tree module taint remains.

## Compiler obligations left open

The pending live record conservatively retains the full native cursor
(56 bytes), maximum (8), mark (4), advance (1) and phase (4): **73 logical
bytes**, before padding. The stored completed result, diagnostic counters,
event arrays and context observations are excluded; this is neither the
physical test-record size nor a measured BPF ABI/stack transport size. A
minimal LLVM liveness record could be smaller, but it still needs the flag,
phase, current tree node and source lifetime/context obligations.

The result answers what a step must preserve and rules out two simplistic
progress facts for this source. It does not produce an automatically inferred
ranking relation, an admitted node-pointer transport contract or a compiled
re-entry runtime. Private immutable arrays make the sampled reader lifetime
simple; arbitrary concurrent XArray mutation and source-required lock/RCU
transitions remain untested. No verifier message, unchanged-budget admission
gain, whole-image statistic or speed claim follows from native matching.

## Evidence retention

One successful build and one successful KVM run are retained under the cited
raw root. There are no discarded failed attempts. It contains compressed
executed source, header/source controls, module/build/disassembly, configuration,
actual guest command, serial stream and complete output archive. The guest
uses `log_buf_len=4M` to retain every case; this changes diagnostic storage,
not verifier semantics. `native/kernel.log.gz` supplies every case and summary.
The four adjacent CSVs total 206,790 bytes, individually below 1 MB.

The native image, canonical IR and BTF are never copied. Scratch archives keep
only this prototype's files and symlinks without following shared build links.
Only byte-matched scratch is removed after this analysis and CSVs are pushed;
compressed raw remains.
