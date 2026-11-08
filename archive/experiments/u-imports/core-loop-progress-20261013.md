# Two BusyBox cores with their original callers

`_find_next_bit` and its actual `find_next_clump8` caller now admit in one
scoped KVM group. **2,048 complete pairs / 4,096 original source calls** match
separate native Linux. No whole-image batch was run; WK's containing admission
and BusyBox closure credit are pending. The coordinator's two-core priority
remains active until the allocator and its callers admit too.

| Original body | Before / after slots | Before / after processed | Result |
| --- | ---: | ---: | --- |
| `_find_next_bit` |150 /282|68 /430| Infinite loop → complete object admitted |
| `find_next_clump8`, calling the real bitmap body |179 /297|106,566 /433|8,193-jump limit → complete object admitted |
| `pcpu_next_md_free_region` |118 /118|60 /60| Nullable `pcpu_chunk.md_blocks` arithmetic remains |
| `pcpu_chunk_refresh_hint`, calling the real allocator body |341 /341|53 /53| Outer restart loop remains infinite to the verifier |

The bitmap gains have full verbose named checks for original globals and the
complete object loads. Its root uses41 total/peak states; its caller42.
The allocator objects are byte-identical in both arms. The earlier synchronous
source-bound split already covers its signed-index scan and gets past the
jump limit. That does not establish metadata construction, publication,
nonnullness or the outer caller's progress. **What still stops the two:**
bitmap has no remaining stop in this scoped core/caller group; allocator needs
checked metadata publication and an actual source proof for the caller's
outer restart. No annotation or invented diagnostic capacity resolves them.

## Generic compiler proof

[The C++ source rule](../../tools/componentizer/idioms/periodic_read_loops.h)
uses the original loop's `mustprogress` contract and a finite modular state.
It selects a read-only nonsynchronizing function, one integer header PHI
through64 bits, an odd constant modular increment, one latch/outside
predecessor and no nested loop. Volatile/atomic reads, writes, non-debug calls
(including machine-state intrinsics), undefined/poison operands and unsupported
operations refuse. No function name is recognized.

An odd increment traverses all2^w states before repeating. On a defined
sequential source execution, this loop's ordinary initialized reads observe
unchanged memory; it has no writes or synchronization. Repeating the header
state would repeat its addresses, reads and branches forever, contradicting
its source progress contract. Thus2^w-1 maximum backedges cover every defined
source path. This is our inference from LLVM's
[progress semantics](https://www.llvm.org/docs/LangRef.html#llvm-loop-mustprogress-metadata).
It does not justify racing, invalid or uninitialized source accesses.
Existing memory, caller, object and lifetime checks remain independent.

The bitmap's shifted unsigned comparison stays unchanged, including wrap.
The existing generic cut saves its exact progress; three synchronous stock
helper levels cover the full2^64 header visits with48 bytes of private state.
Early source completion stops all levels. Arguments and context remain live
for the complete ordinary call. There is no inserted source NULL check, scan
cap, native fallback, new KOperation, verifier rule or budget change. This
extends the same cut shape published by PX2, with a complete source bound
rather than a diagnostic input bound or a runtime pending-result interface.

## Execution and controls

Native Linux separately calls the unchanged extracted bitmap and clump
bodies. A test-only calling-convention adapter retains their actual Linux
LTO conventions. The compiled guest calls the two original interfaces;
its execution fixture admits at449 processed instructions /44 states.
Every comparison checks both results, the exact clump output (including
unchanged output on no match), all1,024 input words, exactly-once prefix,
and neighboring words against an independent bitmap model and the native
record. Inputs cover zero/full/single/random words, empty/partial counts,
65,536-bit scans, unrestricted starts and full64-bit counts with in-buffer
answers. Invalid addresses, concurrent writers and installed live-kernel
calls are not executed or proved. Ordered read traces and timing are not
claimed by this fixture.

Host controls traverse up to a complete16-bit modular period with stride3:
63 complete source/compiled matches. Six refused shapes cover volatile,
atomic, machine-clock, observable-call and writing loops plus absence of the
source progress contract. Previous source-bound/callback controls pass.
The final rule narrows all non-debug calls out of the proof; all eight group
objects and the execution fixture rebuild byte-identically to their actual
KVM inputs. No new guest is claimed for that byte comparison.

Failed setup remains visible: fixture linking first rejects the kernel's
`wchar_size` mismatch; `-fshort-wchar` corrects the test build. Host comparison
first mistakes renumbered debug IDs for body changes, then extraction omits
an address-taken callback; normalized instruction comparison and explicit
callback extraction correct the test. Frozen tool copies initially lose
execute permissions, stopping re-preparation before codegen; copied modes
correct it. The premature unchanged-object receipt from that stopped replay
is retained as `incomplete-artifact-comparison.json.gz`, not used as evidence.
The final successful rebuild has its separate receipt.

Raw: `results/u-core-loop-progress-20261013/`, all compressed;
[2,056 key load/execution rows](core-loop-progress-20261013.csv),
[scoped runner](core-loop-progress-20261013.py). The archive retains complete
compiler headers, frozen products, four small selected source modules,
objects, tests and the caller adapter. Canonical IR, BTF and images are read
in place. LLVM/Clang18.1.3, BPF v3; scope four CPUs/4GiB, execution four
CPUs/1GiB. L1 image `533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`;
native Linux `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Frozen WK084455 stages isolate the loop plugin; selected source/caller modules
are retained from earlier U extractions, not a new complete image preparation.
The before counts therefore describe this exact paired scope, not a
single-commit attribution across WK runs. **Annotations added0 / total1.**
Registration work was committed separately as requested and remains deferred.
