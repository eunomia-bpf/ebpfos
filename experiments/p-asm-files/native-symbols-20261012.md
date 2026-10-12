# Selected native bodies and prototypes

Raw: `results/p-native-symbols-20261012/` (compressed host diagnostics).
[Key CSV](native-symbols-20261012.csv).

| Rule / source correction | Functions newly admitted | Differential test |
|---|---:|---|
| Read ELF bodies alongside BTF for all 172 declared names | 0 claimed | Host only: 81 symbol records per image agree with GNU nm; BTF descriptions unchanged |
| Memory aliases share the public entry; local fallbacks stay inside its CPU dispatcher | 0 claimed | Source and two-image ELF checks; KVM pending SC/WK |

Canonical and fixture-free L1 #23 each have **62 bodies with prototypes,
19 bodies without prototypes, and 91 names with neither**. This describes
those retained images, not SC's pending native-set image or registrations.
Presence alone establishes neither callable ABI nor pointer/context authority.
The CSV supplies original declarations for the body-only group and retains
the inline/macro source-emission work. `__next_mem_range` and its reverse
have eight parameters; their ordinary BPF call ABI remains V/SC work.

Source-proved `__memcpy/memcpy`, `__memmove/memmove`, and `__memset/memset`
pairs share extents in both images. The inventory now selects the public
boundary for these aliases and for local `memcpy_orig/memset_orig` fallbacks;
preserve FSRM/FSRS alternatives, return-destination identity and actual spans.
SC should derive missing prototypes from the cited declarations, retaining
the special APIC field interface and caller/context requirements.

The [scoped reader](../../tools/componentizer/native_set/boundary_census.cpp)
adds optional ELF inspection without changing its BTF-only output. Duplicate
requests retain both symbol observations; absent names remain absent. The
initial LLVM JSON-object build refusal is retained as a reconstructed
diagnostic. No compiler lowering, guest, registration or KOperation ran;
WK remains the sole full batch. Canonical inputs were read in place.
