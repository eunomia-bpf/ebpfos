# Checked nominal inputs for indexed writers

| Rule / WK group | Size | Advanced | Newly admitted | Lost | Differential |
|---|---:|---:|---:|---:|---|
| Nominal writer inputs: fixed-memory authority | 32 | 1 | 0 | 0 | Pending |
| Same rule: scalar access | 10 | 5 | 0 | 0 | Pending |
| Same rule: native pointee | 18 | 1 | 0 | 0 | Pending |
| Nullable/map inputs | 4 | 0 | 0 | 0 | No new admission |
| Regression/admission controls | 7 | 0 | 0 | 0 | Unchanged |

Matching original native/source pointer-bearing record writers retain caller-checked nominal inputs when indexed uses, allocation calls or pointer returns prevent the closed offset walk. Scalar buffers and readers retain their existing handling. This changes no return ABI and proves no bound, stored-pointer lifetime or write permission; ordinary verification still rejects those failures.

Seven functions clear fixed-memory refusal in the controlled baseline. Four admissions remain: `account_user_time`, `dattrs_equal`, `nr_running`, `idle_cpu`. Two functions instead stop earlier at private-map caller inputs; neither counts as progress. Eight common compiler refusals remain. [Every function](INDEXED-NOMINAL-WRITERS-20261015.csv) retains the stops and both inventory IDs. Group labels come from WK's refresh; this new compiler/image context is not an isolated WK delta.

Zero NULL checks are added. Ten changed bodies preserve their check counts; combined root code shrinks25 BPF slots. Existing guard cost in `cpudl_heapify_up` changes26→27 slots; other measured guard costs stay equal. [Per-function counts/cost](INDEXED-NOMINAL-WRITERS-20261015-costs.csv) separates host guard-omission measurements from execution. Cycles are unmeasured.

Final scoped KVM:126 paired loads, U's image `7a2513ccf1be`, four CPUs/4096 MiB, identical pre-inference source authority per pair, unchanged verifier/budgets. Thirty-seven generic host controls pass. No entry executes; WK acceptance and representative in-place differential remain pending.

Raw: `results/v-indexed-nominal-writers-20261015/`, `verdicts-3.json.gz`, `kvm/3.{serial,tar}.gz`, frozen `checks.tar.gz`. Guest1's132 loads inherited stale operation IDs from older prepared IR; guest2's126 loads tested the preceding writer candidate. Both remain diagnostic. Final units are selected freshly from canonical IR and bound to U's image; canonical IR/BTF/images are read in place.
