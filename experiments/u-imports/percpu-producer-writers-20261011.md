# U — remote CPU producer construction screen

| Rule / obligation | Functions newly admitted | Differential test |
| --- | --- | --- |
| Remote per-CPU producer, construction and publication | **0**. Both `init_cea_offsets` and `nr_processes` remain rejected; no product rule or annotation added. | No new KVM or execution. Earlier [paired template-address failures and unchanged GS differential](cpu-template-addresses-20261011.md) remain the evidence. |

The [C++ query](percpu-producer-writers.cpp) follows storage-address users of
only `__per_cpu_offset`, `pcpu_base_addr`, `pcpu_unit_offsets` and
`__cpu_possible_mask` in canonical IR `d391012a6ba4`, read in place. Its
**1,753** records and key counts are in the [CSV](percpu-producer-writers-20261011.csv).
This is host source analysis, not compilation/admission or a whole-image round.

| Storage | Initializer | Direct stores | Loads | Unresolved escapes |
| --- | --- | ---: | ---: | ---: |
| `__per_cpu_offset` | Eight scalar zeros | 1, `setup_per_cpu_areas` | 1,327 | 4 |
| `pcpu_base_addr` | NULL | 1, `pcpu_setup_first_chunk` | 4 | 0 |
| `pcpu_unit_offsets` | NULL | 1, `pcpu_setup_first_chunk` | 10 | 0 |
| `__cpu_possible_mask` | Zero mask | 3 | 295 | 103 |

The original first-chunk source checks a non-NULL base and every possible
CPU's unit mapping. It publishes `pcpu_unit_offsets` before `pcpu_base_addr`;
`setup_per_cpu_areas` subsequently fills the scalar relocation table. Neither
one field's non-NULL state nor array bounds certifies completed construction,
a live remote pointer, or mask/CPU validity. Calls, assembly, integer address
uses and address publication remain unresolved; pointee writes and allocation
lifetimes are not certified by this storage query. Keep those obligations open;
choose no unchecked annotation, read promotion or inserted source guard.

Raw `results/u-cpu-producer-writers-20261011/` retains all commands, the exact
query source, canonical identities, original kernel source and complete query.
The first host build omitted `Module.h` (retained reproducer rejects); the
corrected build passed. An uncached printing attempt was explicitly stopped
at **279.930 seconds**, exit -15, with only 8,192 partial bytes. Sharing LLVM's
slot tracker completed the unchanged storage query in **43.499 seconds**, exit
0. These diagnostic stop/completion times are not a performance comparison.
The first CSV publisher also rejected a Python reserved keyword before writing
its extract; that source/error is retained. Compressed raw is retained; zero
canonical IR/BTF/images were copied.
