# Growing live min/max sample storage and local construction

The replacement grows each sample from 8 to 16 bytes and its three-element
array from 24 to 48 bytes. It keeps the timestamp/value reorder and added
zero-valued `reserved` field from the previous step; the parent grows from
24 to 56 bytes. C++ LLVM/BTF compilation updates the sample stride, the helper
formal, both local sample allocations, their lifetime ranges and their debug
records. The compiled runtime drains the known users, migrates three live
objects, and publishes the two exports and callers together.

The extra sample storage is trailing padding, reserved by an anonymous 64-bit
C field. Clang describes only the two named integer members in BTF/debug data;
the sample's total extent is 16 bytes. No source operation in this supplied
closure observes that padding. This step exercises changed construction and
stride without inventing a new measurement field or a semantic default for one.
The parent `reserved` field still has its declared zero default and checked
reverse conversion.

## Compilation and migration

The source pass recognizes one complete static allocation per local sample.
It replaces its eight-byte allocation with sixteen bytes at the original
alignment and updates exact lifetime start/end lengths from 8 to 16. Unknown
lifetime sizes and dynamic or multi-object constructions refuse. Existing
constant source addresses retain their old interpretation while the compiler
maps named leaves to the new addresses. Both complete object bases continue
to reach the changed helper formal. The BTF/debug records include the new
record and array extents; eight value fragments follow their named fields.

All **51 original memory accesses** remain: 22 at 32 bits and 29 at 64 bits.
Packed loads/stores still convert their register representation for reordered
members. They retain their memory widths and touch only the named fields;
expanding storage does not justify widening an access into padding. Independent
IR inspection checks the two sixteen-byte allocations and four sixteen-byte
lifetime markers as well as equality of every load/store operation-width count.
The access report checks the parent array's 8→16-byte stride.

The migration generator permits retained arrays/records with different extents
when recursive named integer correspondence supplies the conversion. A whole
member byte copy still requires equal extent and representation. Six retained
integer leaves move with their respective BTF layouts. Forward migration zeroes
the complete destination, including padding, then transfers those values.
Reverse migration checks `reserved==0` before writing its destination. The
compiled transaction preserves the active plane on failure, reverses partial
export changes before releasing the writer, and leaves an unavailable inverse
closed and reserved until repaired. It restores no pre-call source snapshot.

The old parent layout hash is
`4b335286132c2691342b12b58448db87a1a2abe07fc392d608eb06654f5a0a4d`;
the grown parent hash is
`8c940cbf2d134429372f812d225bb4c9334ffbddfe711d70f2bccc6fcdb6570e`.
The old-layout caller importing the new export refuses typed ELF linking.
Escaping pointers, dynamic sample addresses and unclosed object calls refuse
source preparation. These are host diagnostics, not admitted programs.

## Separate KVM execution

Each run boots native and eBPF guests separately using KVM, four vCPUs and the
same unchanged Linux 7.1.8 L1 image:
`.build/u-cpu-image-172/fixture-free-image/arch/x86/boot/bzImage`, SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
LLVM 18.1.3 and the restored 23-stage project pipeline compile only this
selected closure. No whole-image batch or canonical IR/BTF/image copy ran.
The standard verifier uses the unchanged 1,000,000-instruction budget and the
pinned image's approved generic memory/argument checks.

The native reference invokes the unmodified original Linux algorithm through
a native-only named-field adapter. It uses the original 24-byte reference
record and does not share the new allocation/address/register transformation.
The adapter is absent from the BPF graph. The compiled guest runs the actual
compiled runtime, generated migration and recompiled Linux source through BPF
test-run syscalls, with no native fallback.

| Raw run under `results/` | Matched evidence per guest |
| --- | --- |
| `rt-sample-growth-20261012-01/` | Eight publications, 97 complete observations, 291 object rows, 112 source calls, 16 copy/publication aborts, four inverse refusals and 256 denied entries. |
| `rt-sample-growth-recovery-20261012-01/` | Eight cancellations, eight unavailable-inverse refusals, eight command-validation aborts, eight later publications, 81 observations, 243 object rows, 112 calls and 192 denied entries; zero unsafe reopenings. |
| `rt-sample-growth-regression-20261012-01/` | Previous same-size sample reorder: eight publications, 97 observations, 112 calls, 16 aborts, four inverse refusals and 256 denied entries. |

All normalized native/eBPF storage, state, ledger and verdict bytes match.
The extractor also checks retained values, current active state after failed
copies, unavailable-inverse exclusion, and later successful publication.
Two held source calls finish in their original version while entries are
closed; late calls refuse. Both code and storage versions remain allocated.

The grown worker admits with **5,766** processed instructions and the manager
with **7,900**, each below the unchanged limit. The loaded worker has 1,573 BPF
instructions, 6,954 JIT bytes and 20 functions. These counts describe the
measured graph; they do not establish kernel-wide type-user closure.

| Eight-sample elapsed time, ns | Native min / median / max | eBPF min / median / max |
| --- | --- | --- |
| Three-object migration/publication | 190 / 390 / 410 | 560 / 605 / 901 |
| Request through drain/refusals/publication | 463541 / 583550.5 / 657999 | 571951 / 657736.5 / 721720 |
| Successful cancellation | 110 / 125 / 220 | 360 / 390 / 420 |
| Fresh migration/publication after cancellation | 190 / 275 / 310 | 580 / 645 / 870 |

Compiled timing includes one BPF test-run syscall; native timing calls C
inside its separate guest. Request time includes deliberate holds and refusal
cases. Eight samples do not establish a worst-case bound. Ordinary-call
performance was not remeasured. The source contains no runtime switching lookup
or counter; representation conversion and changed constant offsets remain
compiler work.

## Evidence and remaining scope

Raw commands, exact inputs, generated C/IR, BTF reports, verifier logs, guest
serial output and complete states are compressed under the run directories
above. [README](README.md) records reproduction. Committed extracts are
[key data](growth.csv), [access mappings](growth-accesses.csv),
[object observations](growth-cases.csv), [storage](growth-storage.csv),
[timings](growth-timings.csv), [recovery objects](growth-recovery-cases.csv),
[recovery storage](growth-recovery-storage.csv) and
[recovery timings](growth-recovery-timings.csv), each below 1 MB.

The domain is three private pointer-free objects and the two known local
construction sites in the closure-complete min/max functions. The source has
no padding readers, escaped references, callbacks, timers or work registrations.
TCP/RxRPC callers are absent from canonical NET=n; this is a test-process
execution of actual Linux functions. General allocators, embedded/by-value
users, escaped/interior reference rebasing, all-context integration, source
registration idioms, independent code patching/loading and executable-reference
retirement remain open. This is bounded evidence for one additional supported
layout construction, not a complete switching or migration proof.
