# Page initialization before a saved list-insertion retry

Question: can `add_page_to_zone_llist` be split at its failed insertion back edge while preserving its **one-time order store before publication**? Unlike the already measured [list insertion](../llist-add-verified-steps/README.md), this function initializes `page->private`, takes its head from a zone argument, and returns void. This prototype measures that prefix and its unsigned width, rather than repeating the generic failed-exchange question. All 615 existing prototype READMEs were read before selection. WK `wk-20261013T221458Z` records `loop_bound` on **841 overlapping BusyBox closures**; this is selection evidence, with zero original admission credit.

Setup: extract the actual canonical Linux body from `mm/page_alloc.c:1527`, then use a C++ LLVM transformation and the existing generic back-edge cut. The consumed signature is `void(ptr zone, ptr page, i32 order)`. Its page is 64 bytes: link at byte 8, private order at byte 40. The zone is 1,216 bytes, with `trylock_free_pages` at byte 1,000. Derive these layouts from IR/BTF in a compiler rule. Existing MC lowering handles both source LOCK CMPXCHG64 pointer sites, retaining sequential consistency, system scope and compiler barriers. No new KOperation, native-set entry, product rule, verifier change or budget increase is introduced.

Separate KVM guests run original native Linux instructions and compiled BPF. The original retains both LOCK instructions; labels before them add no instructions. A C++ parent single-steps the original with `ptrace`, checks the page order and successor **before every atomic attempt**, and stages external head writes to force failures. An observed native clone retains those instructions and matches the original's void completion and all normalized fixture bytes. BPF records the same ordered effects around a real stock map atomic; checked private accessors supply test memory, not native execution of the algorithm. This measures deterministic staged interference, not simultaneous SMP execution.

Result: **648 native originals / 1,296 compiled comparisons, zero errors**. All **6,912 original atomic attempts** pass both publication checks. The uncut BPF control rejects at `infinite loop detected at insn 56`, after 128 processed instructions. Single-step / 16-step group forms admit at **739 / 822 processed instructions**, unchanged limit **1,000,000**. The step, atomic accessor, actor-store accessor and group are independently checked global functions. One cut saves **14 words / 112 bytes**, including eight spills. Both compiled forms match 1,296 one-time private stores, 1,296 volatile head reads, 13,824 atomic attempts, 12,528 external writes, 16,416 total source writes and every pending/final input byte. Single-step pending returns equal all 5,724 original back edges; groups return pending 216 times. Maximum pending counts are 30 / 1.

Exact transformation for workstream U:

1. Capture both object arguments and the 32-bit order once. Phase 0 zero-extends `order` to 64 bits and performs the original eight-byte store to `page + 40`. Preserve this store **before** the volatile head read and every successor store or publication attempt. It happens exactly once per source call, even if later steps return pending.
2. Compute `new = page + 8` and `head = zone + 1000`. Read `*head` once with the source's volatility, store it into `new->next`, then attempt the peeled first compare-exchange, expected=sampled head and desired=new. Success completes. Failure enters the original retry header on its forward edge, using the exchange's returned old pointer. This forward edge is not cut: the first step can execute two atomic attempts.
3. Demote cross-block values and the retry PHI into the record below. [saved-state.csv](saved-state.csv) identifies the exact stored definitions; [source-values.csv](source-values.csv) retains the pre-cut expressions. This is the actual generic output, including entry-only captures that a later liveness pass could remove; it is not a claim of minimum storage.

| Word | Saved value |
|---:|---|
| 0 | Zone argument |
| 1 | Page argument |
| 2 | Order argument, interpreted as unsigned 32-bit |
| 3 | Unused |
| 4 | Phase: 0 initial, 1 retry, 2 complete |
| 5 | Void-completion token 0; sentinel while pending |
| 6 | Captured zone pointer |
| 7 | Captured page pointer |
| 8 | Captured order, truncated to 32 bits then zero-extended |
| 9 | Derived page-link pointer (`page + 8`) |
| 10 | Derived zone-head pointer (`zone + 1000`) |
| 11 | Old pointer returned by the first exchange |
| 12 | Old pointer returned by the retry exchange |
| 13 | Retry expected-pointer PHI: word 11 on forward entry, word 12 after failure |

4. Cut only **`add_page_to_zone_llist.bb.1` → itself**, on the failed retry compare-exchange branch. The diagnostic split block is `source.edge.1`. Copy word 12 into word 13 **before** setting phase 1 and returning pending (0). The page order and most recent successor store remain in source memory; do not replay the prefix or snapshot/restore the page. [boundaries.csv](boundaries.csv) records the edge and retry-block reads (13/9/10/9/12).
5. Resume directly at `add_page_to_zone_llist.bb.1`, bypassing capture, order initialization and the volatile head read. Load the saved expected head from word 13 and the two derived addresses from words 9/10. Store the expected head into `page->pcp_llist.next` **before** retrying the atomic publication. A failure supplies its returned old pointer to the same cut. Never restart from the initial head sample, reload an unrelated current head, or publish before the successor store. Preserve the original compiler barriers and existing atomic order/scope.
6. On success, finish the source void return, store token 0 in word 5, set phase 2 and return complete (1). Pending leaves the sentinel unchanged. Completed re-entry and invalid phase 99 are executed and change no byte. The IR also rejects NULL state; NULL entry is not executed. The group performs at most 16 ordinary calls to the same verified step. It imposes no total source retry cap; the controller's 65,536-entry diagnostic guard fails if exhausted.

Cases cross initially empty/nonempty heads; 0/1/2/7/17/31 forced failures; successive-head, alternating-NULL and final-clear schedules; page offsets 1280/1536/2048; and orders 0/1/15/31/`0x80000000`/`0xffffffff`. The zone occupies fixture offset zero; its head stays at the actual derived offset. Every staged head value differs from the expected pointer. For F failures there are F+1 atomic attempts and `max(F-1,0)` cut crossings, because the first attempt is peeled. In 144 native cases, a high-bit order survives a cut; the corresponding 288 compiled runs preserve the unsigned order and exactly one private store. Final memory checks include all 4,096 input bytes and neighboring canaries. The independent report reconstructs every source event, external write, atomic operand/result and back edge. Pending checks compare the complete native write prefix and every input byte, including order initialization before first publication.

What it teaches: a loop cut must preserve the entry prefix as already completed work. The resume record needs the two derived field addresses and latest failed-exchange head; it does not need to reinitialize the page. In particular `0xffffffffU` becomes `0x00000000ffffffff`, not a signed extension or a four-byte partial store. Separately admitted steps and these finite executions do not establish whole-call termination, live typed-page authority, object lifetime, simultaneous SMP ordering or a production runtime continuation.

Compressed raw: `results/proto-page-zone-20261014-preflight/` and `results/proto-page-zone-20261014-01/`, described in [analysis](analysis.md) and [attempts.csv](attempts.csv). The first incomplete host extraction is retained without assigning a cause or an execution result. LLVM 18.1.3 and the existing diagnostic kernel image are recorded separately from WK's image. Canonical IR/BTF/images are reused in place; no whole-image batch runs.

```sh
python3 experiments/proto/archive/loops/page-zone-verified-steps/run.py --source results/proto-page-zone-20261014-preflight/source.bc.gz --out results/proto-page-zone-repeat
python3 experiments/proto/archive/loops/page-zone-verified-steps/extract.py --raw results/proto-page-zone-repeat
```
