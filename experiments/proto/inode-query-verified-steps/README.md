# Inode version query with conditional retry steps

Question: can `inode_query_iversion` become separately verified steps while retaining the version returned by a failed compare-exchange, its queried-bit exit and its one-time barrier? Completed WK `wk-20261013T221458Z` records `loop_bound` on **841 overlapping BusyBox closures**. Existing prototype READMEs were checked before selection. `inode-version-retry-steps` measured the different `inode_maybe_inc_iversion` operation using source-style native code and load-only scalar BPF; this experiment transforms the actual query IR and executes it. This is selection evidence, with zero original admission credit.

Setup: one canonical Linux body, a C++ LLVM transformation, the existing generic back-edge cut and existing MC lowering for its one aligned scalar LOCK CMPXCHG. Separate KVM guests run the original native function and the compiled BPF forms. The original keeps its volatile version read, actual atomic instruction and actual `lock addl $0,-4(%rsp)` barrier. Two assembler labels add no instructions. A C++ parent single-steps the original with `ptrace`, counts actual atomic/barrier sites and applies a staged version write immediately before each selected exchange. A separately observed native clone retains those instructions and must agree with the original's return and every input byte. Its ordered observations supply the BPF comparison oracle. This is deterministic staged interference, not simultaneous SMP execution.

The BPF fixture uses checked private address encodings, a separately checked word-index atomic accessor and the stock BPF compare-exchange instruction. The sole source barrier uses a **private test binding of the already declared `__mb` boundary**: `probe_fence` emits a BPF atomic add of zero to a private word, then records the event. It adds no product lowering or native-set entry; production registration of that boundary remains separate work. No new KOperation, verifier/kernel change, budget increase or whole-image batch occurs.

Result: **360 original calls / 720 compiled comparisons, zero errors**. Both compiled forms preserve 720 volatile source reads, 260 successful source writes, 3,740 atomic attempts, 3,480 staged writes and 360 explicit barrier events. Every pending/final input byte matches the independently reconstructed write prefix. The uncut control rejects at `infinite loop detected at insn 37`, after 65 processed instructions. The step and 16-call group independently admit at **515 / 598 processed instructions**, unchanged limit 1,000,000; 340/403 BPF instruction slots, 1,784/2,069 JIT bytes. One cut produces **12 words / 96 bytes**, including six spills. Native executes 1,690 back edges, exactly the single-step pending count; the group returns pending 60 times. Maximum pending counts are 31/1.

Exact transformation for lane U:

1. Retain the source's inode argument and derive `i_version` from consumed IR/BTF. This layout has a 504-byte inode and its eight-byte version at byte **272**, field 34. The fixture places complete inodes at offsets 0/512 within 1,024 private bytes. Its scalar encodings grant no live inode authority.
2. Phase 0 captures the inode, computes the version address and performs the original **single volatile read**. If its queried bit (bit 0) is set, execute the original explicit full barrier and finish with that sampled version shifted **logically** right by one. Otherwise enter `inode_query_iversion.bb.2` with the sampled even version. No explicit barrier is executed on this path; its atomic supplies the source ordering.
3. At that header, attempt the original compare-exchange with expected=current version and desired=`current | 1`. Existing MC lowering supplies system-scope sequentially consistent success/failure orders, conservatively retaining the source acquire behavior; the private accessor emits an actual stock atomic. Success finishes from the expected version. Failure receives a new raw version from the atomic, tests its queried bit, and **finishes immediately if that bit is set**, without another write or explicit barrier.
4. Cut only **`inode_query_iversion.bb.3` → `inode_query_iversion.bb.2`**, on the failed-exchange branch whose newly observed queried bit is clear. `source.edge.1` marks the edge **after** that bit test. Copy word 9 (returned old version) into word 10 (retry PHI) **before** phase 1 and pending return (0). The selected path already established an even version and executed a locked exchange. The source's `fenced` boolean has become control flow in canonical IR; it needs no separate saved flag.

| Word | Saved value |
|---:|---|
| 0 | Inode argument |
| 1–3 | Unused |
| 4 | Phase: 0 initial, 1 retry, 2 complete |
| 5 | Completed source result; sentinel until completion |
| 6 | Captured inode pointer |
| 7 | Address of `inode->i_version` |
| 8 | Initial volatile raw-version sample |
| 9 | Raw version returned by the latest compare-exchange |
| 10 | Expected-version PHI: word 8 on initial entry, word 9 after a cut |
| 11 | Exit-version PHI: word 8 for initial queried, word 10 for successful exchange, word 9 for observed queried after failure |

5. Resume directly at `inode_query_iversion.bb.2`. Load expected version from word 10 and address from word 7; form `expected | 1` and attempt the same atomic. Do not re-read the initial version, repeat the explicit barrier, discard the failed exchange's returned value or unconditionally retry after an observed queried bit. [boundaries.csv](boundaries.csv), [saved-state.csv](saved-state.csv) and [source-values.csv](source-values.csv) record the emitted edge, all saved definitions and original PHIs. The record is conservative and has no private array.
6. At `bb.4`, logically shift the selected raw version in word 11 by one, save it in word 5, set phase 2 and return complete (1). Pending leaves word 5 untouched. Completed re-entry changes nothing; phase 99 and NULL state return invalid (2) without source work. The group performs at most 16 ordinary calls to the same independently checked step. No total source-retry cap is introduced; the controller's 65,536-entry diagnostic guard fails on exhaustion.

Cases cross five even starting values (0, 2, 256, `0x7ffffffffffffffe`, `0xfffffffffffffffe`), queried/unqueried bit, 0/1/2/7/17/31 staged failures, three schedules (successive even versions, queried version on the last failed exchange, alternating versions via bit 8), and two inode locations. Initially queried cases bypass the entire interference plan. All staged writes differ from the atomic's expected value. In **50 original cases / 100 compiled comparisons**, a failed exchange observes queried and finishes without any source write. In 180 original cases the initial queried read executes exactly one explicit barrier and zero exchanges. In 140 cases the result differs from the initial version sample. High-bit inputs verify the logical shift. [atomic-attempts.csv](atomic-attempts.csv) lists all 1,870 original/observed attempts; the report independently reconstructs every ordered read, staged write, atomic operand/result, successful source write, barrier and back edge.

What it teaches: a failed exchange is both the next expected value and a possible completion result. The cut belongs after the source's queried-bit decision. Phase identity retains the earlier barrier decision; a separate boolean is unnecessary in this canonical shape. Per-program admission and staged differential execution leave live typed inode authority, lifetime, simultaneous SMP ordering, production barrier binding, runtime continuation and whole-call completion open.

Compressed raw: `results/proto-down-read-trylock-20261014-preflight/`, `results/proto-inode-query-20261014-preflight/` and `results/proto-inode-query-20261014-01/` through `-03/`; [analysis](analysis.md), [attempts](attempts.csv), [measurements](measurements.csv), [coverage](coverage.csv). The first priority preflight retains `down_read_trylock`'s four missing existing preemption/current-task bindings; no low-level operation was built. Two host preparation failures are retained. The first KVM pair passes. LLVM 18.1.3 and the existing diagnostic Linux 7.1.8 image are recorded separately from WK's image. Canonical IR/BTF/images are reused in place.

```sh
python3 experiments/proto/inode-query-verified-steps/run.py --source results/proto-inode-query-20261014-preflight/source.bc.gz --out results/proto-inode-query-repeat
python3 experiments/proto/inode-query-verified-steps/extract.py --raw results/proto-inode-query-repeat
```
