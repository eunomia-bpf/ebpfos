# Core per-CPU counters: narrow arithmetic and actual preparation failures

| Rule / function | Functions newly admitted | Differential test |
| --- | --- | --- |
| Exact GS ADD/SUB/INC/DEC at 8 and 16 bits, original typed CPU area and field authority | **0 canonical admissions yet.** New kernel **172e759b3** is pushed. Matching fixture-free WK image and next containing run pending. | **2,048/2,048** separate-native records: both valid entry contracts, byte/halfword wrapping, ZF/SF, and unchanged neighboring fields. |
| `__mod_zone_page_state` | Still not compiled: dynamic-index GS MOV8rm / MOV8mr. Fixed threshold read lowers. | Not executed. The source's separate accesses and preemption/interrupt requirements remain intact. |
| `_prb_read_valid`, with real compiled callees | Preparation now emits and reaches real KVM. **Reject, 32 processed:** `R2 pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first`. No own-body admission. | Not executed. The descriptor-pointer failure precedes its CPU-number read. |

The C++ decoder and image bindings now cover narrow arithmetic, and the
writer table retains each exact byte/halfword footprint. L1 emits the original
unlocked GS instruction; byte INC/DEC uses **FE**, with the original width,
flags and neighboring bytes preserved. The existing ordinary proof selects
the CPU object, loads/modifies/stores the same scalar field and checks its
bounds and writer. The instruction/proof capacities and verifier budgets are
unchanged. CPU selection occurs separately at each original GS access, with
no address cached across preemption or interrupts. These are instruction-family
observations, not execution of Linux's zone accounting or its exclusion protocol.

**50 host decoder/address controls pass**. Nine KVM loads give **2 admits /
7 refusals**; missing/other-function authority, untrusted/NULL/scalar/already-selected
templates and pointer-as-scalar values reject. Only private ordinary Linux
per-CPU sample storage executes. Product annotations **0 added / 1 total**;
no destination promotion, source check, index clamp or allocator assumption.

Core checks reuse the two affected functions only. `_prb_read_valid` keeps
`desc_read`, `desc_read_finalized_seq`, `get_data`, `memchr`, `prb_first_seq`,
`prb_next_reserve_seq` and compiler read helpers. Both linking original source
and preparing the actual compiled WK units emit: the previously reported CPU
binding stop is not reproduced here. Its KVM failure uses fixture-free L1
**3fde97bea**, image `2cb639d4f871`; it is a real nullable descriptor obligation,
not a new CPU lowering refusal. The zone byte index still has no compiler-carried
bound or live, non-null per-CPU producer. `setup_zone_pageset` assigns an
allocation result without a local NULL check; this source inspection does not
establish that allocation cannot fail or justify a field annotation.

LLVM **18.1.3**. The arithmetic carrier is canonical configuration, frozen
L1 **3fde97bea plus the exact narrow-arithmetic patch**, with the existing
private sample added solely for this test; it excludes concurrent kernel work.
Native Linux runs separately, image `b068d04e3e74`. Four CPUs / 1 GiB; no
canonical IR, BTF or image was copied, and no whole-image batch ran.
The native build takes **406.028 seconds**; that is build time, not OS performance.

Raw: `results/u-core-cpu-20261011/`, compressed source, compiler products,
commands, full verifier logs and separate guest outputs.
[2,115-row CSV](core-cpu-counters-20261011.csv): all decoder controls, nine
load verdicts, every final differential effect, two scoped compilation results,
actual ring-buffer rejection and image identities. WK alone accepts full-image
movement. Next: zone index/producer proof, then the remaining CPU-storage cluster.
