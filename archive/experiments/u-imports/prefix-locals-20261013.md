# Keep source stack objects separate from saved loop values

The compiler now preserves a fixed source stack object when all its address
uses precede every possible resumption and its complete lifetime ends before
every resume header. `acpi_ps_get_arg`'s original stack bookkeeping survives
the cut; its diagnostic step/group each match **7,960 separate-native KVM
results**, giving **15,920 completed comparisons**. Six priority bitmap and
allocator implementations retain named KVM admission. **Original admission
gains 0, BusyBox closure gains 0; original-entry completion and WK acceptance
remain pending.**

[100-row extract](prefix-locals-20261013.csv),
[orchestration](prefix-locals-20261013.py),
[extractor](prefix-locals-extract-20261013.py).
Compressed raw: `results/u-prefix-locals-20261013/`. Only selected existing
source units and fixtures were used; no whole-image batch or canonical
IR/BTF/image copy.

| Rule/control | Result | Differential evidence |
| --- | --- | --- |
| Original source objects before a cut | Before product refuses `escaping_local_storage`; after emits 64-byte state. ACPI step/group admit at 568/647 processed instructions, 30/39 states. | Each matches7,960 native results, preserves source bytes/bookkeeping, 7,960 completed idempotence checks and 7,960 invalid-phase refusals. |
| Initial SSA values stay in registers | Bitmap caller record 104→96 bytes; allocator child 184→176 and caller 448→424. All six named implementations admit on unchanged L1. | Prior four host suites still pass; new object suite completes 3,600 comparisons and six refusal cases. |

`prefix_local_storage.h` checks a static scalar/pointer allocation, transparent
address derivations, complete dominating lifetime ends and reachability from
every resume header. Missing, partial or conditional ends, resumed address
uses, nonstatic storage and stronger unsupported alignment refuse. A lifetime
end alone is insufficient. The allocation stays a fixed stack object at the
physical entry; initialization, lifetime markers, calls, comparisons and
source address stores remain on the original initial path. Its original
address never becomes a private-record address. Initial-only SSA values and
joins stay in SSA, reducing unnecessary persistent spills. Typed carried
pointers retain their existing type and lifetime obligations.

The [ACPI prototype](../../../experiments/proto/acpi-argument-local-prefix-boundary/README.md)
selected this jump-limit failure on 841 overlapping completed-WK BusyBox paths.
This control retains its canonical source body and immutable opcode tables,
using the prototype's diagnostic memory transport and scalar result adapter.
The reader/writer accesses a private array with the original object field
offsets; this is not live ACPI object access or admission of the original ABI.
Native Linux runs separately and executes the original extracted x86 body
with private mutable globals. Cases cover 398 opcode values, five list lengths
(0,1,7,31,65), four indices including `UINT_MAX`, both stack-minimum branches
and unsigned nesting extremes. Each compiled run checks that its three stack
bookkeeping reads occur once. One-step/group produce 14,160/600 pending returns
and 38,040/24,480 entries, including completion and invalid-phase checks.

Stored stack addresses are opaque observations: tests compare the selected
minimum-update branch and stability across pending returns, without asserting
numerical cross-guest equality or a live-pointer correspondence. Intermediate
stack thresholds and general lifetime equivalence remain unproved.

The initial fixture reader rejects an unbounded map offset at 183/262 processed
instructions; both raw failures and actual inputs remain compressed. Its
corrected array calculation uses an exact 32-bit offset, rejects truncation
and checks that offset before access. The fixture array is smaller than 2^32;
this preserves its accepted addresses and effects. No product memory or
pointer permission changes. Final LLVM modules from the final compiler are
byte-identical to those producing the measured objects.

| Priority implementation | Processed | States |
| --- | ---: | ---: |
| `_find_next_bit.step` | 177 | 15 |
| `find_next_clump8.step` / `.group` | 274 /401 | 23 /39 |
| `pcpu_next_md_free_region.step` | 231 | 12 |
| `pcpu_chunk_refresh_hint.step` / `.group` | 1042 /1137 | 85 /95 |

LLVM 18.1.3/BPF v3, libbpf C API, four CPUs/1 GiB, unchanged 1,000,000-instruction
limit. L1 image SHA256
`537ff702503673968d16bad4a5c1b271692e0a2e397764b04bde88f31aa7a9b6`;
separate native image
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Manual annotations **+0, total 1**; new nonnull contracts **0**; new KOperations
**0**; kernel changes **0**. Fresh private records, original argument lifetimes,
whole-call context/epoch and compiled completion remain required. Typed
records, field phases, zone/ring replacement and all-eBPF BusyBox remain open.
