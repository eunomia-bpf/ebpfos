# Migrating a layout whose retained fields move

The next min/max version places its new unsigned 64-bit field before the live
sample array. The record grows from 24 to 32 bytes, and the three retained
samples move from offsets 0–23 to offsets 8–31. BTF-derived C++ compilation
relocates all 37 retained loads/stores in the three original Linux functions.
The compiled runtime migrates the current values, then publishes both exports
and every known caller under the same closed, drained epoch.

Separate native and eBPF KVM guests match eight forward/reverse publications,
97 complete storage observations and 112 original Linux calls. Sixteen copy or
partial-export failures and four checked inverse refusals preserve current
active state. Cancellation on this moved-field layout also matches eight trials,
81 complete observations and 112 calls. The earlier tail layout passes again.

## Source relayout and preparation

`tools/componentizer/migrate/append_layout.cpp` now supports one unsigned prefix
or tail addition for an argument-owned record. Every retained field must keep
its complete type and extent; a prefix moves all retained fields by the same
amount. The selected input is the existing three-function WK min/max closure,
with three owned-record pointer formals and no global objects or escaped pointers.
The compiler identifies that record from source debug types and both BTF layouts,
not from the coalesced LLVM structure name.

For a prefix, it inspects each owned argument's pointer uses. Constant-offset
scalar loads/stores are mapped to the retained BTF field's new offset. Their
widths, values, ordering and alignment remain intact. An access crossing a field
or object boundary refuses. The min and max exports each have eleven relocated
accesses; the private subwindow helper has fifteen. Calls to that helper retain
the complete object base. Relocating the base at each function entry would move
it twice on these nested calls; mapping each memory access instead avoids that.

The emitted source addresses, source record size, member offsets and declaration
order all describe the new layout before the project pipeline and verifier run.
The original comparisons, arithmetic, control flow and direct helper calls remain.
The old source compilation stays unchanged. No bytecode is rewritten or hidden
from verification, and no new lookup or runtime check is inserted into the
ordinary Linux bodies. This measurement does not remeasure ordinary-call timing.

The existing BTF generator emits actual typed C migration: copy the retained
sample array to its new member location and initialize `reserved=0`. Its checked
inverse reads that current added field at offset zero and refuses a nonzero value
before writing that object's destination. Generated size/member assertions bind
the C declarations to BTF. Rebuilt C callers own 32-byte array elements with
samples at offset eight. All three private objects and both min/max entry bindings
are published together; there is no ordinary access to partly migrated storage.

The old layout hash is
`4b335286132c2691342b12b58448db87a1a2abe07fc392d608eb06654f5a0a4d`.
The prefix layout hash is
`af08e6237072e6387bf5f8fc9b403104a5474079321bbef1b50233ca91f17672`.
The actual old contracts still equal canonical BTF. A real old-layout caller
importing the new export refuses standard typed ELF linking before loading.
Host-only compiler negatives also refuse an escaping object pointer, a dynamic
sample address and an unclosed external object user. These are unsupported source
shapes, not verifier admissions or execution results. The tool requires its
argument-owned closure contract; it does not infer arbitrary object producers or
all layout users in an entire kernel image.

## Independent native reference

For the prefix layout, the native guest uses the **unmodified selected Linux
bitcode** under `oracle_` names. A native-only C adapter copies the three samples
into an original 24-byte reference record, invokes the original min or max
algorithm, and copies its result back to the native test's new-layout record.
It leaves the added field unchanged. Thus native comparison does not share the
new LLVM address transformation with eBPF.

The adapter is absent from the BPF object. Both guest bootstrap binaries contain
native reference functions, as in the preceding measurements, but the compiled
mode invokes only BPF test-run syscalls and returns an error on failed execution;
it never calls the native adapter. Native copying is reference-test work, not
product call-path storage copying. The native branch runs in its own Linux guest
and test process, not in actual TCP or RxRPC: canonical NET=n excludes those callers.

## KVM runs and failures

All raw inputs, command output, verifier logs, serial output, cases, full storage,
timings and successful work archives are compressed under these untracked paths.
No whole-image batch ran; canonical IR, BTF and the image were read in place.

| Run under `results/` | What ran | Result |
| --- | --- | --- |
| `rt-prefix-layout-20261012-01/` | First source relayout and typed linking | Host refusal: new source debug members retained old declaration order, so provider/caller BTF contracts differed. No guest ran. |
| `rt-prefix-layout-20261012-02/` | Corrected member order, full moved-field history, independent native algorithm | Both KVM guests: 8 publications, 97 observations, 112 calls, 16 aborts, 4 inverse refusals, 256 denied entries, 0 unexpected failures. |
| `rt-prefix-layout-20261012-03/` | Explicit cancellation, unavailable export inverse and publication validation failures on the prefix layout | Both KVM guests: 8 cancellations, 8 inverse refusals, 8 validation aborts, 8 later publications, 81 observations, 112 calls, 192 denied entries, 0 unsafe reopenings/failures. |
| `rt-prefix-layout-20261012-04/` | Prior tail-layout regression using the revised compiler | Both KVM guests: 8 publications, 97 observations, 112 calls, 16 aborts, 4 inverse refusals, 256 denied entries, 0 unexpected failures. |

The first refusal was correct. Source generation now emits members in the new
BTF declaration order as well as at their new offsets. Run 02 retains the earlier
generic context prose saying “tail addition”; its explicit `prefix_layout=true`,
BTF, compiler report, command flags and executed records identify the prefix case.
Run 03 corrects that prose and the native-adapter comment; the execution algorithm
is unchanged. The failure and these reporting corrections are retained.

Both prefix syscall roots admit on the existing L1 image, Linux 7.1.8, LLVM 18.1.3
and the frozen 23-stage project pipeline. The worker processes 5,762 instructions;
the manager processes 5,736, each at the unchanged 1,000,000 limit. The worker has
1,569 BPF instructions, 6,942 JIT bytes and 20 functions. These are real verifier
and loaded-code observations, not a whole-kernel closure result or a performance
attribution to the new layout.

| Eight-sample elapsed time, ns | Native min / median / max | eBPF min / median / max |
| --- | --- | --- |
| Three-object copy and publication, run 02 | 140 / 165 / 180 | 410 / 425.5 / 550 |
| Request through drain/negative cases/publication, run 02 | 348213 / 407810 / 555406 | 388902 / 445035.5 / 591564 |
| Successful cancellation including export inverse, run 03 | 70 / 80 / 120 | 320 / 340 / 380 |
| Fresh copy/publication after recovery, run 03 | 140 / 160 / 210 | 430 / 460 / 590 |

Compiled times include one BPF test-run syscall; native times invoke C directly.
Request time includes deliberate holds, refusals and recoveries. These eight
samples establish neither a worst-case bound nor a full native/eBPF service
speed comparison. No new call-path overhead claim follows from them.

The reused image is
`.build/u-cpu-image-172/fixture-free-image/arch/x86/boot/bzImage`, SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
No image, kernel or verifier change was made.


## Scope and reproduction

This is a known private three-object domain with explicitly accounted task
entries and two resident code/storage graphs. The compiler supports uniform
retained-field movement with one integer addition; dynamic addressing, escaped
references, source allocations/by-value containers and arbitrary field changes
need other transformations. The supplied callers rebuild their private arrays
from the new C type. General kernel-wide user/object discovery, reference
rebasing, source registration idioms, all-context integration, independent
cross-program code publication and code/storage retirement remain open.

The [README](README.md) gives commands. [Key data](prefix.csv),
[all changed addresses](prefix-addresses.csv), [object state](prefix-cases.csv),
[complete storage](prefix-storage.csv) and [timings](prefix-timings.csv) describe
run 02. [Recovery object state](prefix-recovery-cases.csv),
[recovery storage](prefix-recovery-storage.csv) and
[recovery timings](prefix-recovery-timings.csv) describe run 03. The extractor
checks native/eBPF byte equality, current-state retention, the retained-field
abstraction before new calls, reservation on inverse failure, original native
source selection and the 37 BTF address mappings. The tail regression is included
in the key table; raw stays untracked.
