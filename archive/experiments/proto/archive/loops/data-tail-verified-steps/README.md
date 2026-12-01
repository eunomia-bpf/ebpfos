# Printk data-tail walk across two verified loop cuts

Question: can `data_push_tail` become separately verified steps without losing completed descriptor changes, the inner record cursor, or the outer expected tail when a failed check/exchange restarts the walk? Completed WK `wk-20261013T221458Z` records `loop_bound` on **841 overlapping BusyBox closures**. Current STATUS/scoped failures and all 613 prior prototype READMEs were checked first. The remaining lookup/parsing blockers already have prototypes; this ring-record walk was unmeasured. The overlap is selection evidence, with **zero original admission credit**.

Setup: two actual canonical Linux bodies, `data_push_tail` and its remaining `desc_read` callee. The native original retains the call. C++ inlines that same body in the observation clone and BPF form, uses ordinary LLVM scalar replacement for the 24-byte local descriptor, and applies the existing generic loop cut. Scalar replacement leaves its volatile state cell as eight bytes of private scratch; begin/next become saved scalar values. This does not implement a memory-copy routine. The source's two locked exchanges and empty compiler barriers remain. Python runs commands and extracts reports; C++ uses the libbpf C API.

**Preparation limit:** unqualified existing MC lowering reports changed4/unmapped1: the descriptor-array pointer reload lacks an alignment fact, so its exchange cannot become an aligned BPF atomic. The private fixture supplies four pointer-load alignment facts from its actual aligned arrays (NULL is also aligned); existing MC then reports changed5/unmapped0 and supplies both system-scope sequentially consistent i64 exchanges. Checked private accessors retain byte-span and alignment checks. This is a fixture precondition, **not a production alignment repair or a guarantee inferred for arbitrary Linux objects**. No KOperation, native entry, assembly decoder, product rule, verifier change or budget is added. U still needs a sound source/typed-object alignment argument or the existing declared boundary.

Separate KVM guests run original native Linux code and BPF on private ring memory. Original exchange labels and a label before the failed-walk tail reload add no instruction. A C++ ptrace parent stages external changes at those original sites. An observed native clone retains actual exchanges, agrees with the original's result and every external input byte, and records ordered effects. Its relocated private state cell is checked separately. BPF matches that entire event stream and every pending/final memory prefix. This measures deterministic staged interference, not simultaneous SMP, live printk storage or hardware ordering.

Result: **466 original calls / 932 compiled comparisons, zero errors**. Both compiled forms preserve 99,672 source reads (20,764 volatile), 5,644 atomic attempts, 4,544 writes to descriptors/tail, 1,200 external writes, 10,836 private scratch writes and **142,128 total events**. There are **130 originals / 260 compiled calls** that return false after changing earlier descriptors; those changes remain. Uncut verification rejects at `infinite loop detected at insn 80` after 158 processed instructions. Step/group independently admit at **1,189 / 1,252 processed instructions**, unchanged limit 1,000,000; 755/818 BPF slots and 3,885/4,170 JIT bytes. Two cuts require **45 words / 360 bytes plus eight private scratch bytes**. Single-step pending returns match 114 outer and 4,358 inner back edges; grouped pending returns total 152. Maximum pending counts are 117/7.

Exact transformation for workstream U:

1. Capture the ring pointer and unsigned target logical position once. In the consumed layout the ring is 88 bytes: descriptor-ring count bits 0 and array pointer 8; text-ring size bits 48, data pointer 56 and tail 72. Descriptors are 24 bytes: state/id 0, begin 8, next 16. State occupies the top two bits of an unsigned 64-bit word; ID occupies the lower 62. Derive actual layouts and authority in the compiler. Private offsets do not authorize live accesses.
2. An odd target denotes no data and returns true without source reads. Otherwise `bb.1` reads the tail once, then size bits, and retains the exact unsigned test **`target - current - 1 < (1UL << size_bits)`**, including wraparound. A target already reached or outside the ring-sized window returns true. Do not replace this with signed ordering or a source-length cap.
3. Outer header **`data_push_tail.bb.3`** selects the current tail and sampled size bits. It zeroes the private volatile state cell at fixture offset 192 and initializes carried begin/next scalars to zero, then enters inner header `bb.4`. Preserve those initializations once per outer attempt, rather than once per resumed inner iteration.
4. The inner body freshly loads the data pointer and block ID at `current & (data_size-1)`, indexes the descriptor array by ID, then runs the actual `desc_read`. Keep its first volatile state/id read, conditional begin/next loads between compiler barriers, second volatile state/id read and final state selection. A miss/reserved state skips content reads. Committed, reserved and missing descriptors fail the walk. Finalized/reusable descriptors must point back to the current logical position. A finalized descriptor attempts its original finalized→reusable exchange; its result is deliberately ignored because another context may already have changed it. A reusable descriptor needs no exchange.
5. **Inner cut: `data_push_tail.bb.9` → `bb.4`, phase 2.** First retain the already copied descriptor next position, reload size bits and evaluate the unsigned window test. Cut only when another record is needed. In `source.edge.2`, store **43→30, 42→31, 24→32 and 42→33 before** phase 2 and pending (0). Resume directly at `bb.4`. Words 32/33 supply sampled size bits and next cursor; word 40 preserves the outer expected tail without revisiting the outer header. Do not zero scratch, repeat completed descriptor changes or restart at the initial tail.
6. When the inner walk fails, **`bb.10`** retains its compiler barrier and volatile tail reload. If that tail equals the saved outer expected tail, return false, preserving all previous descriptor writes. Otherwise pass the reloaded tail to `bb.13`. When the walk succeeds, **`bb.11`** attempts the original tail exchange with outer expected tail and copied next position. Success completes true. Failure passes the exchange's returned old tail to `bb.13`; it does not reread memory.
7. **Outer cut: `data_push_tail.bb.13` → `bb.3`, phase 1.** Select the refreshed tail from the failed-walk load or failed exchange, reload size bits and evaluate the same unsigned window condition. If the target is already reached/outside the window, complete true without a further exchange. Otherwise `source.edge.1` stores **27→28 and 44→29 before** phase 1 and pending. Resume at `bb.3`, establish word 40 from word 29, zero only the private descriptor-state cell and initialize the inner cursor from the refreshed tail. Already reusable descriptors remain changed; source state is never rolled back.

The conservative record has 39 spills. Integer words retain original widths by truncation/zero extension; pointer words in this fixture encode checked private addresses. [saved-state.csv](saved-state.csv) and [source-values.csv](source-values.csv) preserve every definition and PHI; [boundaries.csv](boundaries.csv) records both header-load sequences.

| Word | Saved value |
|---:|---|
| 0 | Ring argument |
| 1 | Unsigned target logical position |
| 2–3 | Unused |
| 4 | Phase: 0 initial, 1 outer retry, 2 inner continuation, 3 complete |
| 5 | Completed Boolean; sentinel until completion |
| 6–7 | Captured ring pointer / target |
| 8–9 | Address of text size-bits field / tail field |
| 10–11 | Initial volatile tail / sampled size bits |
| 12–13 | Address of text data-pointer field / descriptor array-pointer field |
| 14 | Current data block ID |
| 15 | Descriptor index masked from that ID |
| 16–17 | Descriptor array pointer read by `desc_read` / selected descriptor address |
| 18–19 | First volatile state/id word / its queried state (i32, including −1) |
| 20–21 | Begin / next copied from the descriptor |
| 22–23 | Second volatile state/id word / its queried state |
| 24 | Size bits sampled after advancing the inner cursor |
| 25 | Volatile tail reloaded after a failed walk |
| 26 | Returned old tail from the tail exchange |
| 27 | Size bits sampled for the outer retry condition |
| 28 | Outer size PHI: word 11 initially, word 27 after outer cut |
| 29 | Outer expected-tail PHI: word 10 initially, word 44 after outer cut |
| 30–31 | Carried local begin / next: zero on outer entry, words 43/42 after inner cut |
| 32 | Inner size PHI: word 28 on outer entry, word 24 after inner cut |
| 33 | Inner cursor PHI: word 40 on outer entry, word 42 after inner cut |
| 34–35 | Selected copied begin / next: fresh words 20/21 on content-read path, carried words 30/31 on miss/reserved path |
| 36–37 | Selected queried state / selected state-id word from first or second descriptor read |
| 38 | Refreshed-tail PHI: word 25 after failed walk, word 26 after failed exchange |
| 39 | Boolean return PHI: false only on failed walk with unchanged tail |
| 40–44 | Extra demoted reloads of words **29, 33, 35, 34, 38**, respectively; retained across nested resumption |

The eight-byte private cell represents the source's volatile descriptor-state scratch. Source scalar replacement removes its begin/next array storage but preserves their carried values in the record. The native original keeps its original 24-byte stack descriptor; only the observation clone relocates the remaining cell. External-memory equality excludes that relocated cell from original/clone comparison; independent final-state and BPF prefix comparisons include it.

Completion stores word 5, sets phase 3 and returns complete (1). Pending preserves word 5. Done and phase-99 re-entry are effect-free (complete/invalid respectively); NULL-state rejection is present in the IR but not a separate executed case. The 16-call group invokes the same independently verified step with no total walk/retry cap. The controller's 65,536-entry diagnostic guard fails if exhausted.

Cases use 0/1/2/7/17/31 blocks, 64 descriptor slots and a 1,024-byte data ring. Eight profiles cover finalized, reusable, mixed, reserved, committed, mismatched ID and incorrect begin in finalized/reusable descriptors. Five schedules use no interference, one/three failed tail exchanges, descriptor exchanges changed externally to reusable, or a tail advance past a bad block before its reload. Two layouts cross descriptor-index wrap and, in the second, 64-bit logical-position and 62-bit ID wrap. Extra cases cover odd, behind, outside-window and inside-record targets. There are 210 false returns, 60 cases with ignored failed descriptor exchanges, 50 with a changed failed-walk tail and 18 that complete after a failed tail exchange with no own tail write. The independent report reconstructs each ring, algorithmic result, final state, atomic/actor sequence and edge count; it replays every ordered read/write and checks all 4,096 private input bytes.

What it teaches: an inner continuation must preserve the outer expected tail separately from its advancing cursor. An outer retry resumes from the refreshed tail and repeats the source's local initialization while retaining completed descriptor changes. Failed descriptor exchanges, failed walks and failed tail exchanges have three different continuations. The private alignment contract, live object authority/lifetime, concurrent descriptor changes between its two reads, SMP ordering, runtime resumption and whole-call progress remain open.

Compressed raw: `results/proto-data-tail-20261014-preflight/` (root/closure extraction and unresolved assembly preflight), `results/proto-data-tail-20261014-01/` (private aligned-array preparation and first successful KVM pair/report). [Analysis](analysis.md), [attempts](attempts.csv), [measurements](measurements.csv), [coverage](coverage.csv). Canonical IR/BTF/images are reused in place; no whole-image batch.

```sh
python3 experiments/proto/archive/loops/data-tail-verified-steps/run.py --source results/proto-data-tail-20261014-preflight/closure.bc.gz --out results/proto-data-tail-repeat
python3 experiments/proto/archive/loops/data-tail-verified-steps/extract.py --raw results/proto-data-tail-repeat
```
