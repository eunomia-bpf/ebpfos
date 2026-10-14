# Original hardware helpers, bulk registration

| Group | Size | Newly admitted | Differential |
|---|---:|---:|---|
| Original TLB broadcast/synchronization and FPU word-load helpers | 5 bindings; 3 source callers | 0; scoped compilation0→0 | No entry tests; one KVM boot registers1,600 IDs, rc0 |

Raw: `results/p-native-hardware-bulk-20261014/`.
[Entries/reasons](native-hardware-bulk-20261014.csv),
[all caller failures](native-hardware-bulk-20261014-callers.csv),
[counts/image](native-hardware-bulk-20261014-summary.csv).
All1,595 previous BTF prototype graphs match; unchanged Linux headers provide
all five bodies/prototypes. No new KOperation, kernel/verifier change or full run.

WK `112157Z` ranks `flush_tlb_mm_range`185, `kernel_fpu_begin_mask`184 and
`flush_tlb_kernel_range`183 overlapping BusyBox paths. The existing early
source-boundary pass raises native calls24→34 across the same three originals.
Both TLB callers still require typed CPU/context storage (U); FPU setup reaches
its separate anonymous `FNINIT` instruction, with no primitive C boundary.
Already-inlined diagnostics gain no compilations. Proposed frame/slot extensions
are withdrawn; their source, compiler and failures remain raw.

WK image: `.build/p-native-hardware-bulk-20261014/image`,
[compiler definition](native-hardware-bulk-20261014.def), checker215e4ffe8.
[Image capture definition](native-hardware-bulk-20261014-capture.def) retains
header bodies; it registers exactly the same names/flags/contracts. The compiler
uses registration-only entries for these five to avoid unsupported reconstruction.
All six native-import checks pass; source lowering retains the CSV failures.
Original source modules are `.build/p-native-hardware-bulk-20261014/caller-source-{tlb,fpu}.bc`;
their remaining failures are not admissions or WK causal deltas.

A missing private header in the minimal source snapshot and a retired `pahole`
stop the initial preparation. Borrowing the original header and the retained
v1.31 tool resumes this same image; both failures remain raw. The frozen link recipe also retains the existing
`helpers.o` symlink fix; its shared hunk stays outside this commit. No canonical asset
is copied. P keeps native/extern bindings; U CPU storage, V caller types, SC targets.
