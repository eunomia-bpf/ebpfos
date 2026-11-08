# Replacing the layout of packed min/max samples

The next version swaps each sample's timestamp and value fields and keeps the
new reserved field before the sample array. The owned record is 24→32 bytes;
its nested sample stays eight bytes but changes from `{t,v}` to `{v,t}`.
C++ BTF/source compilation rebuilds every affected formal, local sample,
constant field address and packed register value. The compiled runtime migrates
all three current objects and publishes both exports and their known callers
in one closed, drained epoch.

Separate native and eBPF KVM guests match eight publications, 97 complete storage
observations and 112 original Linux calls. Sixteen copy/publication aborts and
four reverse-domain refusals preserve current active state. Cancellation on the
reordered layout also matches eight trials and 112 calls. The earlier prefix
and tail layouts pass again.

## Why address movement alone is insufficient

Linux loads and stores a complete sample as an `i64`, copies that word to other
samples, and extracts the timestamp from its low half. Moving the word's address
without changing its register representation would extract the value after this
reorder. Splitting each word into two memory accesses would also change its
access width and footprint.

`tools/componentizer/migrate/value_relayout.cpp` derives named integer-leaf
correspondence from both BTF layouts through `value_layout.h`. It finds three
parent-record arguments, the helper's sample argument and two local sample
allocations in the selected original Linux closure. Local allocations retain
their eight-byte extent and lifetime. Direct helper calls retain complete object
bases; each callee compiles its own accesses against the new record layout.

The source has **51 memory accesses: 22 at 32 bits and 29 at 64 bits**. Each
retained access must cover complete integer leaves which remain one contiguous
group of the same extent. The compiler keeps its load/store instruction and
width, maps its address, and rearranges the packed bits in registers when
necessary. A wide load produces the original logical word representation; a
wide store converts that representation to the new physical word. It creates
no extra memory accesses. The 29 packed operations swap the two 32-bit halves.
The original scalar comparisons, arithmetic, branch structure and helper calls
remain. Alignment metadata follows the actual moved address; two local timestamp
stores change from eight-byte alignment to four-byte alignment while keeping
their 32-bit width. The source accesses are ordinary non-atomic operations.
No general concurrent atomic-layout transformation is claimed.

The compiler rebuilds parent/sample debug records and arrays in the new BTF
member order and offsets. Eight source value fragments move with their named
fields. Updating only the parent record would leave local construction and the
helper's third argument interpreting the old sample layout. The input requires
this complete argument/local typed closure; globals, escaped pointers, dynamic
addresses, by-value signatures and local allocation-size changes require other
transformations. It does not discover arbitrary source object producers.

`typed_migration.cpp` now descends through a retained array/record whose field
order changes. It emits typed C assignments for the six retained integer leaves
and BTF-derived member-offset assertions. Unchanged representations still use
the existing whole-member copy. Forward migration initializes `reserved=0`;
reverse checks its current value before any target write. Default and name
correspondence remain declared semantic assumptions, not conclusions from BTF.

The old parent layout hash is
`4b335286132c2691342b12b58448db87a1a2abe07fc392d608eb06654f5a0a4d`.
The reordered parent hash is
`e69e60b6e9fcf153ad4f123e647146930c0cf9f4caf1f647d166e6e916f248bf`.
The real old-layout caller importing the new export still refuses typed ELF
linking. Host-only source negatives refuse an escaping pointer, dynamic sample
address and unclosed external object user. None of these rejected objects is
loaded or executed.

## Independent native reference and observations

The native guest invokes the unmodified selected Linux bitcode under `oracle_`
names. Its native-only adapter transfers `t` and `v` by name into an original
24-byte reference record, runs the original algorithm and transfers the fields
back by name. It does not share the new LLVM register/address transformation.
The adapter is absent from the BPF object; the compiled bootstrap branch only
invokes BPF test-run syscalls and never falls back to native code.

The controller and extractor compare each retained field's value rather than
requiring old/new object bytes to be equal. Within each actual layout, every
normalized native/eBPF control, ledger and storage byte must match. The extractor
independently disassembles the original and evolved source IR and verifies equal
load/store operation-width counts, totaling 51. It checks complete contiguous
leaf coverage, the 29 two-field packed mappings, current-state retention on
abort, fresh complete publication and failed-inverse exclusion. These checks
and finite execution histories are diagnostics, not a general migration theorem.

## Executions and failure history

All paths below are under untracked `results/`; commands, exact inputs, generated
C/IR, compiler reports, verifier output, serial logs, states and timings are
compressed and retained. No whole-image batch ran.

| Run | What happened |
| --- | --- |
| `rt-packed-reorder-20261012-01/` | Host source-preparation refusal: new code confused BTF model sizes in bytes with debug/member sizes in bits. Corrected array strides, record/allocation extents and array debug sizes; no guest ran. |
| `rt-packed-reorder-20261012-02/` | Source compilation, migration and typed linking passed; runner accidentally appended the new transform argument to the original-contract command. Corrected that command; no guest ran. |
| `rt-packed-reorder-20261012-03/` | Both KVM guests: 8 publications, 97 complete observations, 291 object rows, 112 Linux calls, 16 copy/publication aborts, 4 inverse refusals and 256 denied entries. |
| `rt-packed-reorder-20261012-04/` | Both KVM guests: 8 cancellations, 8 unavailable-inverse refusals, 8 publication-validation aborts, 8 later publications, 81 observations, 112 calls and 192 denied entries. |
| `rt-packed-reorder-20261012-05/` | Previous prefix-layout regression: 8 publications, 97 observations, 112 calls, 16 aborts, 4 inverse refusals and 256 denied entries per guest. |
| `rt-packed-reorder-20261012-06/` | Previous tail-layout regression: the same counts as run 05 per guest. |

All successful runs have zero native/eBPF state differences and zero unexpected
failures. Run 04 has zero unsafe reopenings. Two original-source callers finish
while admission is closed; no source snapshot is restored after their work.
Reordered samples with a current nondefault reserved field refuse reverse
migration. A partial export change is undone before writer release; an
unavailable inverse keeps the writer reserved until the injected journal word is
repaired. Later old calls and fresh migrations use current retained values.
Both code and storage graphs stay allocated.

The unchanged L1 image is Linux 7.1.8:
`.build/u-cpu-image-172/fixture-free-image/arch/x86/boot/bzImage`, SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
LLVM 18.1.3 and the frozen 23-stage project pipeline compile the actual source.
The two reordered syscall roots admit: worker **5,766** processed instructions,
manager **5,425**, each at the unchanged **1,000,000** limit. The loaded worker
has 1,573 BPF instructions, 6,954 JIT bytes and 20 functions. No kernel change,
verifier budget increase, bytecode rewriting, private verifier/JIT or canonical
IR/BTF/image copy was used. Masks and shifts isolate representation bits in
source IR; they do not mask memory addresses or hide accesses from verification.

| Eight-sample elapsed time, ns | Native min / median / max | eBPF min / median / max |
| --- | --- | --- |
| Three-object migration/publication, run 03 | 160 / 185 / 210 | 420 / 465 / 520 |
| Request through drain/refusals/publication, run 03 | 374853 / 697583.5 / 929024 | 361729 / 455690 / 800949 |
| Successful cancellation, run 04 | 50 / 85 / 120 | 320 / 330 / 371 |
| Fresh migration/publication after recovery, run 04 | 121 / 140 / 750 | 411 / 465.5 / 510 |

Compiled measurements include one BPF test-run syscall; native measurements
invoke C directly. Request time includes deliberate holds and failures. Eight
samples establish no worst-case bound or complete kernel-service performance
comparison. Ordinary-call timing was not remeasured. Representation conversion
is compiler work; it inserts no runtime switching lookup/counter in the Linux
functions.

## Scope and reproduction

The native reference runs the selected Linux functions in a test process, not
actual TCP/RxRPC services; canonical NET=n excludes those callers. The measured
domain contains three private pointer-free objects, known task entries, immutable
prepared graphs and unchanged local allocation extents. General kernel-wide
users/producers, pointer rebasing, layout changes requiring new allocations,
all-context integration, independent cross-program publication, code/storage
retirement and source registration idioms remain open.

[README](README.md), [key data](packed.csv), [all accesses](packed-accesses.csv),
[object observations](packed-cases.csv), [complete storage](packed-storage.csv),
[timings](packed-timings.csv), [recovery objects](packed-recovery-cases.csv),
[recovery storage](packed-recovery-storage.csv) and
[recovery timings](packed-recovery-timings.csv). Raw stays untracked.
