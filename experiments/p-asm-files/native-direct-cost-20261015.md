# Matching native ABI: direct calls and scoped cost

LLVM MC decodes the real loaded x86 JIT code: each measured boundary is one **five-byte direct CALL to the original native symbol**, with no adapter or indirect dispatch. No kernel/verifier change.

| Group | Size | New source admissions | Cost / check |
|---|---:|---:|---|
| sched_clock | 2 diagnostic loads | 0 | 11.11–11.16 ns/call |
| ktime_get | 2 diagnostic loads | 0 | 23.64–24.55 ns/call |
| get_random_u64 | 2 diagnostic loads | 0 | 29.82–30.46 ns/call |
| Shared framework readback | All successful manager loads | RT/WK pending | Both controller configurations compile; 5 decoder controls pass |

All six marked loads execute. Costs give the range of two copies’ median paired (native loop minus empty loop)/4,096: 31 alternating pairs after ten warmups, guest CPU 0. **They include the native body and call-site bookkeeping; boundary-only overhead is not isolated.** Five loop counts and all 1,860 measured samples are retained. Three unmarked controls reject -13.

One shared post-load hook captures every manager-loaded entry without entry-name handling or ordinary-call work. Its in-place replay remains pending: the previous RT image path was retired. This scoped timing uses the existing component syscall test-run facility, supplies no replacement execution credit, and adds no replacement path. Incompatible record bridges remain experimental and withheld.

The first marked guest executes timings but JIT export returns EFAULT from reused info counts. A fresh request for owned buffers fixes all three later readbacks; both attempts remain. Linux 7.1.8 #6, Clang/LLVM 18; borrowed image SHA `5b663475275d4dbaa8e9b7322486dd06f4734ff7f71f5c8eda86317363a662c5`. No canonical input copy or whole-image batch.

[Calls](native-direct-cost-20261015-calls.csv), [timings](native-direct-cost-20261015-timings.csv), [samples](native-direct-cost-20261015-samples.csv), [controls](native-direct-cost-20261015-controls.csv). Compressed raw: `results/p-native-direct-cost-20261015/` (three guests, build receipts, `step-inputs.tar.gz`). P owns native ABI/bindings; SC keeps checked dispatch.
