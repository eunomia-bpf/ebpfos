# Read slices before loop captures

| Rule / group | Size | Newly admitted | Differential |
|---|---:|---:|---|
| Run existing C++ closed-read lowering before loop captures / WK scalar accesses | 65 | **3:** `pcpu_next_md_free_region`, `pcpu_next_fit_region`, `name_to_int` | **4,096 original `name_to_int` native/eBPF results match** |

[CSV](READ-SLICES-BEFORE-CAPTURES-20261015.csv). Source field descriptions disappear into callback storage before late read lowering can close their uses. Schedule the existing pass earlier; incoming memory requirements, source branches, stores, widths, alignment and volatile reads survive. No pointer capability, nullable-field promotion, per-CPU lowering, kernel change, KOperation or budget change.

Final whole-group KVM: **65 scalar failures plus both walk regressions, 134 paired loads, 0→3 admissions, zero losses**. All 67 baseline ELFs match WK `221552Z` exactly, with its real support bodies retained. Twenty-six objects change; reversing only the early read outlining restores all 67 original IR bodies exactly. The rebuilt current pass matches all67 early IR outputs and the differential;50 pipeline/cache controls pass. The earlier standalone diagnostic left ten bodies unchecked; its receipts are retained and receive no final group credit.

**Still stopped:** 62/65 scalar-group functions and both walk regressions. `legitimize_links` and `terminate_walk` still pass `mem(sz=240)` into a trusted `nameidata` step; a valid typed frame producer/transport remains required. Stronger checks stay. WK acceptance and BusyBox/whole-image deltas are pending.

The differential compiles the saved original Linux IR to native x86-64 in a separate guest and compiles its actual eBPF caller/callee together. All 1,026 accepted numbers and 3,070 rejected strings match; the previous-pipeline control rejects without execution. An initial caller linked after packet lowering produced 1,026 mismatches; that failed diagnostic is retained. Original allocator/walk mutators were never executed.

Raw: `results/v-scalar-read-slices-20261015/`, including checked `checks.tar.gz`. Frozen compiler `4bdeb2c4fd`, LLVM18.1.3, unchanged L1 image `351475e5dc93`; admission four CPUs/4GiB, differential four CPUs/1GiB with separate canonical native image `20261006-2d3e88d9f`. Canonical inputs are borrowed.
