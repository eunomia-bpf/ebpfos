# Initialize an iterator once, then acquire and publish its current node

Question: can `klist_iter_init_node` run as separately verified retry steps while preserving the iterator writes before acquisition and the conditional current-node store afterward? All **619 existing prototype READMEs** were read first. The earlier kobject prototype already measures the reference-count retry itself; this experiment asks about the enclosing iterator's output stores, including the observed-zero exit. No prior prototype measures this function.

Selection: WK's STATUS links the BusyBox worklist `wk-20261013T184705Z`, where this function has a `verifier_limit` rejection on **841 overlapping recorded-graph paths**. The newer completed full run `wk-20261013T221458Z` stops earlier at `pointer_provenance: # invalid mem access 'mem_or_null'`. Both facts appear in [priority.csv](priority.csv). The private fixture isolates the retry and output-store question; **original admission gain is zero**, and no BusyBox execution or live pointer-contract repair is claimed.

Setup: extract the actual canonical Linux body, with its reference acquisition already inlined. C++ retains all its source branches and cuts only the failed-exchange back edge. The consumed IR has a 32-byte `klist_node`, its four-byte reference count at byte **24**, and two iterator pointer fields at **0/8**; LLVM represents those iterator accesses using its 16-byte `list_head` layout. The list argument is only stored, never dereferenced. The selected module does not contain complete `klist` or named `klist_iter` types; do not infer their full layout from this fixture. Existing MC lowering supplies the original LOCK CMPXCHG32 as a system-scope sequentially consistent LLVM exchange. No new KOperation, native entry, product rule, verifier change or increased budget is used.

Separate KVM guests run the uncut original native body and the compiled forms. Native retains its original pointer stores, volatile count read, actual LOCK instruction and volatile saturation store. An assembler label adds no instruction before the exchange. The C++ parent single-steps the original, checks both iterator fields before every exchange, and stages four-byte external count writes at that label while preserving the neighboring four bytes in the ptrace word. A separately observed native clone agrees on all normalized input bytes and records ordered effects. BPF uses private addresses and separately checked word-index accessors with actual aligned four/eight-byte loads and stores. This is deterministic staged interference in a userspace fixture inside KVM, not simultaneous SMP execution or a live Linux iterator.

Result: **504 native originals / 1,008 compiled comparisons, zero errors**. All **4,488 original pre-exchange checks** find the list field initialized and current-node field NULL. Both compiled forms match **972 source reads, 8,976 atomic attempts, 8,352 external writes and 3,480 source writes**, including **2,640 pointer stores** and **216 volatile saturation stores**. Initialization occurs once in every call, even NULL-node and zero-count calls. Publication occurs in 312 originals / 624 comparisons; a failed exchange observing zero leaves the current node NULL in 120 originals / 240 comparisons. Every pending/final input-byte prefix agrees.

The uncut control rejects at `infinite loop detected at insn 40`, after 64 processed instructions. Step / 16-call group independently verify at **600 / 654 processed instructions**, unchanged limit **1,000,000**; 388/451 BPF instruction slots and 2,044/2,329 JIT bytes. One cut produces **16 words / 128 bytes**, ten conservative spills, and no source loop in the step. The 14,368-byte diagnostic map includes oversized frame/input/trace capacity, not just saved state. Single-step pending totals **4,056**, exactly the original back-edge count; grouped pending totals 144, with maximum pending counts 31/1.

Exact transformation for workstream U:

1. Capture list, iterator and node arguments. In `klist_iter_init_node.bb.0`, perform the original eight-byte pointer store `i->i_klist = k`, derive `&i->i_cur`, then perform its eight-byte NULL store. Keep these stores before the node NULL test and initial volatile four-byte reference read. A NULL node completes immediately **after both initialization stores**. Initial zero also completes with the initialized list field and NULL current node.
2. At `bb.2`, use the saved i32 expected count, form `old + 1` with the original 32-bit arithmetic, and attempt the same four-byte exchange. Preserve its returned old value and equality result. Success enters `bb.4` with the **winning expected count**. Failure enters `bb.3`; if the returned count is zero, take the original exit without another exchange or current-node publication.
3. Cut **`klist_iter_init_node.bb.3` → `bb.2`**, only when the failed exchange returned a nonzero count. `source.edge.1` marks the edge after that test. Copy **word 12 → word 13** through i32 truncation/zero extension, then set phase 1 and return pending (0). The count carried into resumption is the exchange's returned count, not the initial read or failed desired value. [boundaries.csv](boundaries.csv) records the exact edge/header, and [source-values.csv](source-values.csv) maps the original definitions.

| Word | Actual saved value |
|---:|---|
| 0 | List argument |
| 1 | Iterator argument |
| 2 | Node argument, possibly NULL |
| 3 | Unused |
| 4 | Phase: 0 initial, 1 retry, 2 complete |
| 5 | Completion value 0 for this void source; sentinel while pending |
| 6 | Captured list pointer |
| 7 | Captured iterator pointer |
| 8 | Captured node pointer, used for eventual publication |
| 9 | Address of iterator's current-node field, iterator + 8 |
| 10 | Address of node's four-byte reference count, node + 24 |
| 11 | Initial volatile i32 count, zero-extended |
| 12 | Latest returned old i32 count from compare-exchange, zero-extended |
| 13 | Retry expected-count PHI: word 11 initially, word 12 after a cut |
| 14 | Exit-count PHI: winning word 13 on success, zero on initial/observed-zero exits |
| 15 | Demoted reload of word 14, used for saturation and publication decision |

4. Resume directly at `bb.2`. Reload expected count word 13 and count address word 10. Keep the original atomic width, barriers and ordering. **Do not repeat either iterator initialization store, reload the initial count, or recompute publication from an old entry value.** Captured node word 8 and current-field address word 9 remain available across arbitrarily many pending returns. The generic record is conservative, not minimum storage; [saved-state.csv](saved-state.csv) lists every actual stored definition.
5. In `bb.4`, evaluate the original **i32** signed test of `old | (old + 1)`. If its sign bit is set, `bb.5` performs the source's volatile four-byte store of `0xc0000000` to the count **before** any current-node store. No warning helper remains in this configured IR. In `bb.6`, test the saved exit old count against zero. Only its nonzero branch `bb.7` writes captured node word 8 through captured current-field address word 9, as one eight-byte pointer store. Thus initial/observed zero never publishes; an old value of `0xffffffff` may exchange to zero, then saturate and still publish because the winning **old** count was nonzero.
6. At `bb.8`, store completion value 0 in word 5, set phase 2 and return complete (1). The source returns void; the zero is the diagnostic completion payload, not a Linux return value. Pending leaves its sentinel unchanged. Done re-entry and phase 99 are executed and change no byte; invalid returns 2. NULL-state rejection exists in IR but is not executed. The 16-call group uses the same independently checked step with no total source retry cap. The controller's 65,536-entry guard reports exhaustion as a diagnostic failure.

Cases cross nine initial raw counts (0, 1, 2, `0x3fffffff`, `0x7ffffffe`, `0x7fffffff`, `0x80000000`, `0xc0000000`, `0xffffffff`), 0/1/2/7/17/31 forced failures, three schedules and three placements. Node offsets are 128/256/384, iterator offsets 640/672/704, list offsets 0/32/64 within the same 1-KiB input allocation. Eighteen NULL-node/NULL-list controls still clear both iterator fields from nonzero poison. Schedules use positive counts, zero on the last failed exchange, or alternating sign/bit-8 changes. The report independently reconstructs every initial pointer store, count read, expected/desired/observed exchange word, external write, back edge, saturation store and conditional pointer publication. The controller replays the complete ordered write prefix against every input byte after each pending and complete return; native and compiled independent final-state models also pass.

What it teaches: retry resumption must bypass output initialization while retaining both the output-field address and the node to publish. A zero observed during acquisition completes with the already initialized iterator; it must not restore a stale current node or publish the failed candidate. Source saturation precedes publication and uses the winning old count. These finite comparisons and separate program admissions leave live typed-field authority, reference ownership, lifetime, simultaneous SMP ordering, runtime resumption and whole-call progress open. The newer WK pointer stop remains unresolved.

Compressed raw: `results/proto-klist-init-20261014-preflight/` and `results/proto-klist-init-20261014-01/`; [analysis](analysis.md), [attempts](attempts.csv), [measurements](measurements.csv), [coverage](coverage.csv). Both guests pass on the first run. A report-only access-width assertion initially expected a space where LLVM prints a comma; the original report/failure and repaired report remain compressed, with no guest or compiler rerun. Canonical IR/BTF/images are reused in place; no whole-image batch runs.

```sh
python3 experiments/proto/archive/loops/klist-init-verified-steps/run.py --source results/proto-klist-init-20261014-preflight/source.bc.gz --out results/proto-klist-init-repeat
python3 experiments/proto/archive/loops/klist-init-verified-steps/extract.py --raw results/proto-klist-init-repeat
```
