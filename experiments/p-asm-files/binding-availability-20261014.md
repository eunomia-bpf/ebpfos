# BusyBox binding availability, 2026-10-14

WK `184705Z` greedy_80 bindings: **178 trace static calls, 33 PMU, five other bound calls, 32 assembly entry/label/data references**. Almost all block **841 overlapping BusyBox paths** (`asm_load_gs_index`: 842). P owns import/extern/direct-binding availability; SC retains indirect target sets. The 37 P root failures receive no individual work. [Inventory, failures and verdicts](binding-availability-20261014.csv).

| Generic rule / group | Size | Newly admitted | Differential check |
|---|---:|---:|---|
| Import native extern cells used only for scalar reads or pointer-versus-NULL comparisons | 7 actual callers | **1: `x86_pmu_disable`** | One paired KVM load matrix, 7×2; executable IR identical |
| Existing/new metadata controls | 67 | Host diagnostics | Calls, escapes, non-NULL comparisons, atomic reads, layout mismatches and ambiguous unions remain excluded |

The C++ import checks the complete fixed-offset source/image cell layout and every use. Pointer presence supplies no callable value, pointee graph, write right or non-null contract; the original pointer load and comparison remain. Six callers retain their existing stops because their uses exceed this interface. Native entries/image stay **241 declared / 182 registered / 59 unavailable**; no hardware lifting, new KOperation, per-entry differential or entry execution.

Both final arms use WK's existing compiler-derived destination-authority table (382 rows, byte-identical), generated only from the seven scoped modules after lowering. The initial empty-authority negative reaches `x86_pmu_disable`'s two per-CPU stores and correctly rejects; the final candidate admits its named body while baseline stops at `.data..read_mostly`. This is scoped admission, not BusyBox closure or replacement execution. Raw: `results/p-binding-availability-20261014/` (compressed commands, actual inputs, initial/final failures, compiler snapshots, BTF/ELF census). The census reads all 248 names; initial key targets cannot authorize later callback updates, and opaque pointer/missing-type diagnostics remain SC contract/target-set obligations.

Fixed inputs: WK `221458Z` driver, loader, field tool and other plugins; the type plugin pair differs only in this rule. Image `.build/p-native-binding-bulk-20261013/image`, SHA256 `9c2866817e6498283d41c58f305766defba35c1aa5a6cd58a56bfbab94966c32`. No separate whole-image batch. Two owned 240-second KVM guests attempt power-off, halt and are reclaimed by the host. WK's next source build can consume the rule and the existing 182-entry image.
