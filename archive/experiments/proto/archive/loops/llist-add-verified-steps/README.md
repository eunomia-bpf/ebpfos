# Lock-free list insertion with saved failed-exchange state

Question: can `llist_add.15339` become separately verified steps while preserving the successor stored before publication and the head observed by a failed compare-exchange? WK `wk-20261013T221458Z` records a `verifier_limit` rejection on **841 overlapping BusyBox closures**. This canonical specialization takes only the new-node argument; its head is the global `pidfs_free_list`. All 606 existing prototype READMEs were read before selection; none measured this insertion. The count is selection evidence, with zero original admission credit.

Setup: one canonical Linux body, transformed in C++ with the existing generic back-edge cut. Existing MC lowering decodes its two aligned LOCK CMPXCHG pointer operations as system-scope sequentially consistent LLVM compare-exchanges. The private BPF accessor emits the stock BPF atomic compare-exchange instruction and is independently verified. No new KOperation, native declaration, kernel/verifier change, product change or budget increase is made.

Separate KVM guests run original native code and BPF. The native original retains its volatile head read, successor stores and actual LOCK instructions. A C++ parent uses `ptrace` single stepping to stop immediately before either original instruction, check that the successor already equals the expected pointer, and apply a staged external head write. Two assembler labels locate those instructions and add no instruction. A separately observed native clone uses the same schedule, retains the actual instructions, and agrees with the original's result and every normalized input byte. BPF uses checked private pointer encodings and identical staged writes around a real map atomic; native supplies only the comparison oracle. This is deterministic staged interference, not simultaneous SMP execution.

Result: **108 native originals / 216 compiled comparisons, zero errors**. All 1,152 original atomic attempts pass the pre-publication successor check. The uncut control rejects at `infinite loop detected at insn 46`, after 103 processed instructions. Single-step and 16-step group objects admit at **776 / 829 processed instructions**, unchanged limit 1,000,000; step, CAS accessor, word-index atomic accessor and group are independently checked. One cut produces **12 words / 96 bytes**, including six spills. Both compiled forms match 216 source head reads, 2,520 source writes, 2,304 actual atomic attempts, 2,088 staged external writes and all pending/final input bytes. Native executes 954 back edges; single-step pending returns match exactly. The group returns pending 36 times. Maximum pending counts are 30 / 1. In **48 cases**, the return differs from the emptiness of the initially read head.

Exact transformation for workstream U:

1. Preserve the actual specialization: the new node is the sole argument; `pidfs_free_list` is the head. Both `llist_head.first` and `llist_node.next` are eight-byte pointer fields at offset zero. The fixture binds the global head to offset zero; new nodes occupy offsets 64/128/192. Derive production bindings and layouts from the consumed IR/BTF. The source's aligned pointer exchange remains a pointer exchange; the diagnostic scalar encoding grants no live typed-pointer authority.
2. Capture the new-node argument once. Phase 0 performs the original **single volatile head read**, stores that value into `new.next`, and attempts the entry compare-exchange. Success finishes. Failure enters the retry header by its original forward edge, with the observed old pointer returned by that operation. This forward edge is **not cut**. Consequently the initial step can execute two source atomic attempts; later resumed steps execute one.
3. Demote cross-block values and incoming PHIs into the following persistent record. No private array or packed aggregate is carried. Existing lowering plus ordinary LLVM simplification exposes scalar flag comparisons and pointer PHIs; the prototype's aggregate-PHI splitter reports zero changes for this body. [saved-state.csv](saved-state.csv) gives every stored definition and [source-values.csv](source-values.csv) gives the exact pre-cut PHIs.

| Word | Saved value |
|---:|---|
| 0 | New-node argument |
| 1–3 | Unused |
| 4 | Phase: 0 initial, 1 retry, 2 complete |
| 5 | Completed source boolean; sentinel until completion |
| 6 | Captured new-node pointer |
| 7 | Initial volatile head sample |
| 8 | Old pointer returned by the entry compare-exchange |
| 9 | Old pointer returned by the retry compare-exchange |
| 10 | Retry expected-pointer PHI: word 8 on first entry, word 9 after a failed retry |
| 11 | Exit predecessor PHI: word 7 on entry success, word 10 on retry success |

4. Cut **`llist_add.15339.bb.1` → itself**, only on the retry compare-exchange's failure branch. The diagnostic `source.edge.1` marks that edge. In that block, copy the just-returned old pointer from word 9 into word 10 **before** setting phase 1 and returning pending (0). The previously completed `new.next` store remains in source memory. [boundaries.csv](boundaries.csv) records the actual cut/header and all header reads (10/6/6/9).
5. Resume directly at `llist_add.15339.bb.1`: load the saved expected pointer from word 10 and new-node pointer from word 6; **first store the expected pointer into `new.next`**, then attempt the same atomic head publication with expected=word 10 and desired=new node. Retain the source compiler barriers and the existing atomic's system scope/order. Do not restart the initial volatile head read, reuse the initial expected pointer or publish the new head before its successor store. A failed retry supplies another observed old pointer to the same cut; a successful retry supplies its expected pointer to the exit join.
6. Compute the source return only after success: word 11 identifies the head immediately before the winning exchange, and `word11 == NULL` is the returned empty-list answer. The initially sampled head does not determine it after interference. Store the boolean in word 5, phase 2, and return complete (1). Completed re-entry changes nothing; phase 99 and NULL state return invalid (2) without source work. Pending leaves word 5 untouched. The group makes at most 16 ordinary calls to the same verified step. No total source-retry cap is introduced; the controller's 65,536-entry guard fails on exhaustion.

The cases cross initially empty/nonempty heads, 0/1/2/7/17/31 forced failures, three external-write schedules (successive nodes, alternating node/NULL, final clearing when it changes the head), and three new-node locations. Every staged write differs from the expected pointer and therefore causes a real failed exchange. `ptrace` observes all original successor stores before publication; the native clone and BPF record expected/desired/returned words, all successor stores, external writes, successful publication and back edges. The independent report reconstructs the complete ordered event sequence and winning result. The controller checks the native write prefix against every byte after each pending/complete return, independent final memory, the result sentinel and effect-free done/invalid re-entry.

The initial source body already duplicates the first attempt outside its loop. With F forced failures, actual atomic attempts are F+1 and cut crossings are `max(F-1, 0)`. This explains successful first-failure paths with no pending return; it is not a skipped retry. [atomic-attempts.csv](atomic-attempts.csv) lists all 1,152 original/observed attempts.

What it teaches: failed compare-exchange output is the next iteration's expected head. Saving only the entry sample loses that update; using an atomic exchange followed by a successor store publishes an incompletely linked node. The cut must follow the failed operation and save its returned pointer, and resumption must perform the next successor store before publication. Static per-program admission and staged differential execution do not establish live typed-list ownership, pointer lifetime, simultaneous SMP ordering, runtime resumption or whole-call completion.

Compressed raw: `results/proto-llist-add-20261014-preflight/` and `results/proto-llist-add-20261014-01/` through `-04/`, described in [analysis](analysis.md) and [attempts.csv](attempts.csv). Failed preparations and the alignment rejection remain visible. LLVM 18.1.3 and the existing diagnostic Linux 7.1.8 image are recorded separately from WK's image. Canonical IR/BTF/images are reused in place; no whole-image batch runs.

```sh
python3 experiments/proto/archive/loops/llist-add-verified-steps/run.py --source results/proto-llist-add-20261014-preflight/source.bc.gz --out results/proto-llist-add-repeat
python3 experiments/proto/archive/loops/llist-add-verified-steps/extract.py --raw results/proto-llist-add-repeat
```
