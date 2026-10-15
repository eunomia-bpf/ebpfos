# Cost of read-only scheduler bodies on real task inputs

Question: how much of the remaining per-call cost comes from losing a known
task pointer's safety proof at the function interface?

Setup: freeze the completed `103846Z` table at selection, then reconcile WK's
newly completed `113914Z` table: 190 own-body admissions. All 20 measured/control
ELF forms reproduce byte for byte from its five selected inputs. Inventory all 190 and inspect LLVM frame objects. Add direct-call
measurements for five previously untimed task readers. The native and compiled
arms boot separately in KVM with one measurement image and TSC clock. Both
call the real Linux functions on the actual current task; binding, references,
locking and clock reads remain outside individual calls. The verifier and JIT
are unchanged, and every program undergoes normal verification.

At nice 0, medians of three copy medians for 1024-call window means, ns/call:

| Function | Native, separate guest | Compiled baseline | Checked task input |
|---|---:|---:|---:|
| `task_prio` | 2.139 | 3.350 | 2.461 |
| `task_can_attach` | 2.441 | 3.359 | 2.490 |
| `sched_task_on_rq` | 2.441 | 3.965 | 2.451 |
| `select_task_rq_idle` | 2.148 | 3.057 | 2.490 |
| `select_task_rq_stop` | 2.139 | 3.057 | 2.490 |

Result: 45 admitted objects, 75,840 matching timing windows, 15,298,080 timed
source calls, five rejected NULL callers and 45 rejected context-root bindings.
Maximum 13 processed instructions under the unchanged 1,000,000 limit. Four
nice cohorts supply 20 function/cohort conditions, eight distinct consumed
field values across the five functions. Single-call and batched tails are
retained separately; clock brackets dominate the single-call floor.

What it teaches: preserve the actual producer's proof through a **checked**
function interface. Replacing an untrusted task input with a trusted input,
which every caller must establish, lets ordinary verification remove the NULL
path and protected-read address checks. The compiler-emitted body bytecode is
unchanged in that control; the resulting JIT body shrinks by 46 bytes. Explicit
LLVM NULL-branch deletion then gives identical JIT bytes and no additional
instruction-level gain. The measured compiled-form reduction is 0.56–1.51ns
across 20 case medians; copy/address effects and anomalous native-control phases
remain visible in the CSVs, with no claim of sub-nanosecond precision.

Whole-set ranking is **still open**. A reporting-time WK refresh reached 198
admissions (post-freeze.csv); the census here remains the explicit 190-function
113914Z freeze. 62 earlier scalar measurements have
identical normalized body bytecode in this table, but used a different image
and remain historical. PELT has lost admission at real-storage preparation,
so its earlier table result is outside the frozen admitted set. 123 admitted
functions have no timing here. The complete frame census finds spills in ten
functions/148B: cputime_adjust 56B, select_idle_core 24B and vruntime_eligible 16B
are largest; their execution costs remain unmeasured. 52 native boundary sites
in 46 functions and ten untimed loop bodies also need real execution setups. These rows are never priced zero.

[Analysis](analysis.md), [U/V/P handoff](handoff.md),
[190-function coverage](inventory.csv), [medians/contrasts](summary.csv),
[medians and tails by copy](latency.csv), [JIT shapes](jit-shapes.csv).
Raw: `results/proto-sched-task-body-cost-20261015-01/`.
No product change, new operation, verifier change or real-entry replacement.

Reproduce: `run.py --out results/<unique-run> --stage prepare`, then
`image.py --out ...`, then `run.py --stage native` and `--stage compiled`.
The image builder borrows the native machine object and original build inputs
in place; it adds only this native test carrier. `spills.py --out ...` produces
the complete frame census (`--latest` selects the reconciliation inputs); `history.py --out ...` compares historical scalar
bytecode. `report.py --out ... --native <attempt> --compiled <attempt>` extracts
the actual runs. Final source reproduces all 20 measured/control ELF files
byte for byte; initial failed setups remain compressed in the raw directory.
