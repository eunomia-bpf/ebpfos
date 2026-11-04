| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Apply existing native-name finalization at C-exported ELF emission | 0 new admission credit; **2 scheduler entries newly linked together** (`print_rt_rq`, `print_dl_rq`) | 11 host controls; identical 1,096 executable bytes; 9 complete BusyBox blocks equal native, including 2 with both entries active; rollback restores 2/2 |

The common controller publishes both entries in one journal, updates their generation and restores them after normal completion and injected workload failure. Twenty entry-byte checks match actual JIT exports. **Scheduler linked in place: 2 in this scoped run.** This is not a combined run with RT's larger cohort; individual function hits and per-call cost remain unmeasured. These bodies' prior independent admissions are not credited again. [Functions](functions.csv), [arms](arms.csv), [workload](workload.csv), [journal](journals.csv), [bytes](entry-bytes.csv).

The C-export path bypassed subprogram finalization. Libbpf interpreted a real adapter's `___` as a flavor separator; final ELF preparation now invokes the existing checked-name rule. The [130 catalog names](binding-class.csv) describe potential scope, not 130 measured loads. Native adapter bodies, all 8,517 registrations and all 78,186 original non-DATASEC BTF records remain unchanged. The measured component adds zero instructions. [Code](code.csv), [types](types.csv), [identities](identities.csv).

Initial activation lacked the common runtime API. Reused the exact published RT object and appended five prototypes/complete type closures without renumbering existing IDs; no new kernel source, verifier rule, budget or KOperation. The next attempt reproduced the name failure before the final rule. [Attempts](attempts.csv), [diagnostics](diagnostics.csv). LLVM18.1.3, actual four-CPU/2GiB KVM; inherited 2,048-subprogram L1 ceiling, differing from upstream256, unchanged.

Also read all [67 saved prototype failures](saved-prototypes.csv): 59 UNKNOWN/8 FUNC_PROTO. Their source context/type obligations remain; this naming rule claims no removal. WK remains the only full batch.

Raw: `results/p-sched-boundary-intake-20261017/` (failed and final guests, compressed source/tools/objects and exact generated image). [Archive inventory](archives.csv), [reusable handoff](handoff.csv). Canonical inputs were borrowed in place.

After `5b97bd5bf` and its analysis/CSVs reached origin/main, retired17 owned paths:1,253 files/2,461,184,000 allocated bytes,including three published raw runs and obsolete native views. No active file/mapping consumer or canonical input was removed;two current native image views,the complete compiler snapshot and the reusable handoff remain. [Retirement](retirement.csv). The raw paths above are historical after this retirement.
