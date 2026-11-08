# Incoming work and component-data removal

The mapping-accounting component now has a differential test of incoming work
against removal of its owned object. The stable compiled entry and replaceable
manager use the same product C writer. Acceptance first retains one source
operation, invalidates the preceding zero scan and blocks destruction. Removal
first closes the actual owned descriptor; the incoming operation is refused
without changing its record. No runtime algorithm or verifier rule changes.

The subject remains the original `vm_stat_account` closure, reached by Linux
mapping and execution paths. Its private full 1,216-byte `mm_struct` owns the
four accounting fields. The existing runtime replacements, typed registration
rollback, descriptor rotations and 128 BusyBox-generated requests run before
the two new orders. This fixture does not replace live Linux entry bindings.
The allocator's earlier generated layout migration and rollback remain recorded
in [the preceding analysis](reference-handover-analysis.md); no new allocator
guest or layout change is claimed here.

## Actual execution

Raw roots, all local and untracked:

| Root under `results/` | Execution and outcome |
|---|---|
| `rt-parking-removal-20261013-01` | Host controller build fails on a hidden C++ struct tag; no guest |
| `rt-parking-removal-20261013-02` | Native completes; compiled controller returns 3 after three race states because the test reader uses a closed map descriptor |
| `rt-parking-removal-20261013-03` | Repaired separate native/eBPF four-CPU KVM pair |
| `rt-parking-removal-regression-20261013-01` | Fresh separate native/eBPF parking regression with the diagnostic pause absent |

The image is read in place from
`.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage`,
SHA-256 `533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
The guest reports Linux 7.1.8 #6 SMP PREEMPT, Clang/LLD 18.1.3. The retained
compiler plugins and seven lowering stages are the same as the preceding
parking run, restored from the selected component archive. Both original
provider objects are byte-identical. No canonical IR, BTF or image is copied,
no new KOperation or native bridge is built, and no whole-image batch is run.
Native source bodies execute only in the separate oracle guest.

The new interleaving control is test C compiled through that pipeline. It pauses
immediately after the real writer claim in acceptance or removal. Its small
control map is shared by both manager objects and the stable entry, with their
BTF versions extracted by the existing C++ tool. CPU 2 executes the held call;
the main controller is pinned to CPU 1 for the competing operation. The pause
uses the existing bounded `bpf_loop` test pattern and has an explicit timeout
verdict. Ordinary builds compile it away. C++ controls the test timing and reads
state; product C makes every acceptance, scan, publication and close decision.

## The two orders

Both tests start with source code absent and a complete zero scan. The first
holds acceptance of operation 62000, flags 2, five pages. Concurrent removal
returns `EAGAIN`; the input, returned execution record and complete object bytes
are unchanged. On release, acceptance publishes one waiting record. The saved
zero scan returns `ESTALE`, and a fresh scan/removal returns `EBUSY`. Fresh
original source code is loaded over the same owned object, its two typed
exports are republished, and it executes that request once. Bound completion
marks the input done; a duplicate returns `EALREADY` and leaves the completed
effect unchanged. Source code and its effects then drain and close again.

The second holds removal after the fresh complete zero scan. Concurrent offer
62001 returns `EAGAIN`, preserving the completed record and object. On release,
removal closes the last data descriptor and clears the reference. Retry returns
`ENODEV`; it accepts no input and executes no source code. The existing final
map-ID lookup confirms that the object has disappeared, and stable entry
acceptance after lifetime end also refuses.

The primary pair completes 154 accepted operations and 356 original Linux
calls per guest, with zero failures. Source references load/close 18 times with
17 publications; runtime references still load/close/publish nine times with
eight held replacements. Data acquisition/release remains 25/25, with no lost
owned map. The final four fields are 231/13/17/149: the racing accepted operation
adds five pages to total and data; the refused operation adds nothing.

The failed compiled reader used the source object's closed descriptor 29 after
all source programs closed. The correct descriptor was already held by the
runtime's data reference. The repaired reader uses that reference; runtime
ownership and acceptance algorithms stay unchanged. All 27 completed native
streams from the failed pair remain identical to the repaired native pair, and
the three completed compiled race states remain identical. The first host
failure is repaired with explicit C++ `struct` tags. Its source capture also
records the pre-control-build CPU-affinity addition separately.

## Verification and measurement

[Extractor](extract_parking_removal.py) compares complete functional streams,
checks writer generations, conserved input, full object storage, completion
multiplicity, descriptor lifetime and the unchanged original providers.
The fresh regression completes the preceding 153 inputs/354 calls and preserves
all 25 preceding parking streams. Its two management objects and stable entry
have identical executable ELF sections to the preceding run, and contain no
test-pause symbol. ELF debug metadata can differ with source line changes.

There are 108 comparisons: 52 fresh native/eBPF streams, 25 preceding
parking streams, three executable-section controls, 27 completed native histories
from the failed pair, and one three-state compiled prefix. Initial extraction
incorrectly compared the private `rt_parking_request` export context with the
manager's context. Restricting that comparison to the actually shared
`rt_reference_data` and `rt_storage_hold` types repairs the report; the saved
`report-private-request-error.log.gz` records it. No guest rerun or verifier
change follows that reporting repair.

| Measurement | Native | Compiled |
|---|---:|---:|
| Runtime publication median, us | 1.490 | 7.170 |
| Source publication median, us | 4.585 | 21.286 |
| Stable acceptance median, us | 1.335 | 3.430 |
| Whole ordinary entry median, us | 59.722 | 135.858 |
| Acceptance-first held window, us | 284.066 | 331.208 |
| Removal-first held window, us | 274.396 | 382.108 |

Verifier work in the diagnostic pair is 11,074 instructions for each management
version, 1,653 for the stable entry and 1,404 for the independent runtime owner.
The regression remains 7,993/113/1,404 respectively. Both original source roots
remain 371/359. Every actual load retains the 1,000,000-instruction limit.

The adjacent `parking-removal-*.csv` extracts retain results, all eleven race
states, full input/workload histories, metadata, contracts, raw failures,
verifier work and timing samples. Each CSV is below 1 MB. Counts and medians
are checked from actual guest output before publication. Timing includes the
test-run boundary and controller transport; the held windows deliberately
include the diagnostic pause. It does not isolate ordinary source-call cost
or establish zero runtime overhead.

This is a bounded test of two controlled writer orders, not a proof of arbitrary
interleavings, eventual drain, IRQ/NMI/device holders or complete real caller,
alias and producer discovery. The stable inventory has a fixed shared layout
and two supplied input/execution records. Live BusyBox replacement remains zero;
this step contributes execution evidence for the object-lifetime protocol.

```sh
python3 archive/experiments/rt-component-runtime/run_load.py --parking-removal --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a --out results/RT-REMOVAL
python3 archive/experiments/rt-component-runtime/run_load.py --runtime-parking --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a --out results/RT-PARKING-REGRESSION
python3 archive/experiments/rt-component-runtime/extract_parking_removal.py --run results/RT-REMOVAL --regression results/RT-PARKING-REGRESSION --attempt results/rt-parking-removal-20261013-01 --counterexample results/rt-parking-removal-20261013-02
```
