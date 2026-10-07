# Private queue construction — 2026-10-07

| Complete original source body | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `__init_waitqueue_head` | 1 | 1 | 1 |
| `__init_swait_queue_head` | 1 | 1 | 1 |

Both are singleton source closures in the canonical Linux `2d3e88d9f` /
LLVM18.1.3 input. Their three physical parameters remain unchanged: the
source-layout object, name and lock-class key. The latter two are unused in
this configuration; the fixture passes NULL. Saved matching-image addresses
are `ffffffff812a5820` and `ffffffff812a5840`, respectively. Neither function
occurs in the historical 1,012-function BusyBox trace. This is configured-image
closure credit, not additional measured BusyBox execution.

## Compiler form and soundness

The [written design](../../docs/idioms/kernel-writes.md#private-self-pointer-construction-pilot-design)
preceded the pilot. The C++ LLVM/libbpf analysis retains each original
four-byte lock initialization and both volatile eight-byte self-pointer
stores. It records six source writes: two complete numeric-union zero
representations and four bounded subobject borrows from argument 0, offset 8.
The exact BTF destination pointee is `list_head`; no integer address is
recovered, pointer cast authority added or runtime object imported.

The initial stock load rejected the pointer spill from a constructor into its
caller's stack frame. The generic C++ placement pass now uses LLVM's ordinary
IR inliner for a nonrecursive private constructor when its source and
destination borrow derive from the same argument and the actual caller owns
stack storage. LLVM inlining legality is checked. The component linker's
`noinline` staging hint does not prevent this placement; treating it as a
safety restriction reproduced the same rejection, also retained in the raw
evidence. Complete source bodies and their memory operations remain compiled.
The original function/field declaration is retained on the cloned writes.
No verifier or limit changes, bytecode repair or native helper is involved.

The final program has **one actual loaded BTF/JIT function**,
`write_closure_driver`. Both source constructors are inlined into it: ten
surviving instructions are attributed to each constructor across the two
call-order branches, with twelve further attributions to the source's
already-inlined `INIT_LIST_HEAD`. Do not interpret these counts as independent
constructor admissions or three JIT subprograms. Source extraction, final
closure and inlined-body reports are archived; the object has zero undefined
symbols. The stock checker sees the real allocation, GEP, pointer spills and
dereferences in one frame. The field report grants no pointer lifetime or
ownership.

## Whole private state and result

The compiled driver owns two guarded, unpublished 24-byte source objects.
It seeds distinct lock words and all four padding bytes in each object;
both pointer cells initially hold NULL. Both source constructors run in each
case, in both call orders. All four final links are checked against their
actual expected self-address before reporting normalized offsets. Both stored
links of each object are dereferenced to check the opposite link, while the
caller allocation is live. Final lock words, padding, pointer identities and
all surrounding guards are checked. No raw pointer address or state hash is
exported instead of those checks.

Separate **four-vCPU native-source and BPF KVM guests match 1,024 paired
cases, zero differences**. A fresh four-vCPU load of the exact object in the
canonical NET=n image also passes: **6,430 analyzed instructions**, unchanged
**1,000,000 limit**, states per instruction / total / peak **12 / 409 / 93**;
**one JIT subprogram, 632 bytes**. Execution uses post-removal test bed
`e5604910b` with NET/test_run enabled. The canonical saved IR, raw BTF, config,
symbol map and image remain the source of identities; the overwritten ELF is
not treated as a new input. The separate native oracle executes the original
source stores. This is neither substitution into native Linux nor an eBPF boot.

Host results: **18 subobject/zero-storage controls**, **8 placement controls**,
**76 prior write controls**, **11 global-write controls**, and **237 M2 tests**
pass. Negative cases include middle/one-past/adjacent/negative/dynamic
projections, mismatched pointees, partial/nonzero/pointer-bearing/atomic union
writes, uncontracted/unproven-recursion/global/export placement and different source
arguments. Source stores remain byte-for-byte identical through write analysis.
The source report format for modules without projections remains unchanged.
The retired Python product generators remain absent: **0/82** present.

U's distinct scoped source contributions move **39→41 compiled / admitted /
running** (+2 each); the private-write/consumer subset moves **35→37**.
Latest independently published M2 result: **59/21,462** (`b9c45460`); its
current join excludes inlined roots, so these two scoped body proofs add no
headline credit in this run. Complete subsystem admissions and KVM switches stay
zero. Lock acquisition/release, IRQ context, shared publication, ownership
transfer, arbitrary constructor entry contexts and all-eBPF boot remain open.
L1 provides no new primitive for this private construction subset.

## Evidence and reproduction

Raw output, full verifier logs, the rejected frame-spill cases, commands,
source write/body reports, host controls and actual identities:
`results/u-queue-init-closures-20261007.tar.gz` (60426592c29cdcf4cc31f023010069f585a51ce59ad8b2c0913840d4d68f0971).
Cited source/final bitcode, object, BTF fixture header and active tools remain
in `.build/u-queue-init-closures/`; redundant build outputs are pruned after
the archive is checked byte-for-byte: 68 files / 500,988 payload
bytes verified; 173,544,528 bytes of redundant build outputs removed.

Object SHA-256: `c9acf68885e609c9b656526cffcf0c95e1175644084cff0ca6ab479cbd7fa57b`.
Final bitcode SHA-256: `087038405f66dbbe042fb4767be733f431af253b248f88bf46f6c91b5fd92b74`.

```sh
python3 experiments/u-imports/run-write-closures.py --pilot queueinit \
  --source-linker .build/u-global-write-closures/component-link \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-queue-init-closures \
  --results results/u-queue-init-closures-20261007
```
