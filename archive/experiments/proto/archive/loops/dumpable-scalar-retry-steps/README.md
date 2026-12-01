# Scalarize a flags retry before cutting its back edge

Question: can projecting `set_dumpable`'s aggregate retry PHI into scalar fields make a returning step possible, while preserving changes to the unrelated flags and the peeled first exchange?

WK `221458Z` records `loop_bound` on **842 overlapping BusyBox recorded-graph closures**, also listed in the `184705Z` worklist. Current STATUS blockers/next layer and all 628 earlier prototype READMEs were checked first. The [earlier prototype](../dumpable-flags-verified-steps/README.md) answered a different, negative question: the unchanged cut refuses this aggregate, even after ordinary optimization. It emitted no split object and ran no compiled source. This experiment applies scalar projection, then measures admitted execution with staged failed exchanges; it does not repeat the earlier unchanged-cut study.

**Result: 1,512 original-native calls / 3,024 compiled comparisons, zero errors.** Each compiled form reproduces all 34,020 native events and all 512 input words per case. The report reconstructs every one of **5,940 pending records**, including unused words.

| Form | Admission | Verifier instructions processed | BPF slots | JIT bytes | Comparisons |
|---|---|---:|---:|---:|---:|
| Scalarized, uncut fixture | 8,193-jump limit | 114,676 | — | — | 0 |
| One verified step per entry | admitted | 415 | 330 | 1,768 | 1,512 |
| Up to sixteen ordinary calls | admitted | 475 | 393 | 2,046 | 1,512 |

The instruction limit stays 1,000,000; all checker semantics/budgets remain unchanged. Historical WK's loop refusal and this fixture's jump-limit refusal have different contexts. This table is a same-image fixture comparison, with zero WK admission or live replacement credit. No timing claim is made.

## Setup

The original configured LLVM body comes from Linux `fs/exec.c`. Its flags field is an aligned i64 at byte **1,136**, field 48 of the retained 1,216-byte enclosing layout. Fixtures place complete records at offsets 0 or 2,048 in 4,096 private input bytes. Every other word is poisoned and compared unchanged.

The body accepts requested i32 values 0/1/2. Its unsigned guard rejects 3, -1, INT_MIN and INT_MAX before any flags access. Although the C source contains `WARN_ON`, this configured LLVM body has no warning call/trap on that branch; such effects in other configurations are untested. The valid branch reads the flags once, then attempts `(expected & ~3ULL) | value` with a real locked i64 compare-exchange. A first failed exchange enters the retry loop. Subsequent failures supply the next expected word; they do not trigger another initial read.

C++ `shape.cpp` uses the existing MC pass for both actual LOCK CMPXCHG64 sites (`changed=2 unmapped=0`). It projects the aggregate PHI with the existing prototype field-splitting helper, simplifies inserted/extracted fields, then applies the unchanged generic loop cut. The private BPF atomic accessor uses the normal stock 64-bit compare-exchange instruction, with bounds/alignment checked independently. Source compiler barriers and sequentially consistent lowering remain. No native entry, KOperation, new assembly lowering or product file is added.

The native guest executes the actual configured source body with both original LOCK instructions and its volatile read. Two instruction labels add no machine instructions. Ptrace stages eight-byte changes immediately before selected exchanges, checks expected operands and source-site order, then reads every input word. An observed native clone retains those instructions and must agree with the original and the independent model before supplying the event oracle. The compiled forms run in a separate KVM guest against that oracle. These are deterministic staged interleavings, not simultaneous SMP execution.

Both real four-vCPU guests reuse `.build/wk-typed-store-20261014T092314Z/image/arch/x86/boot/bzImage`, SHA-256 `2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`, Linux 7.1.8 #6, LLVM/LLD 18.1.3. This is WK `093522Z`'s typed-pointer checker image, not historical `221458Z`'s image. Existing approved generic verifier extensions remain; no kernel/verifier/JIT change occurs. Ordinary sleepable syscall programs use the normal kernel verifier and JIT.

## Exact transformation for workstream U

The four original blocks are renamed `dumpable.bb.0` through `.3` in source order. Raw `scope.ll.gz`, `machine.bc.gz` and `shape-1.log.gz` retain each stage.

1. Original `.preheader` (`dumpable.bb.2`) carries a `{ i8, i64 }` PHI. Its only live projection is field 1, the **returned old word**. For each aggregate field, construct a scalar PHI with exactly the same incoming blocks and that field extracted from each incoming aggregate. Replace each aggregate extraction with its matching scalar PHI. Existing inserted-value/instruction simplification removes the unused prior-success field and tuple construction. The surviving retry PHI is i64. The current exchange's success test remains a separate local predicate; do not substitute a prior flag or a fresh memory read.
2. Phase 0 captures the original mm/value arguments. Retain the unsigned invalid-value exit in `.0`. On valid values, `.1` zero-extends the checked value, derives the flags address and performs exactly one volatile read and the peeled first exchange. First-attempt success completes immediately.
3. The first failure copies its returned word 10 into retry-PHI word 12 and enters `.2` **within the same step**. It is not a back edge. Thus the first entry can attempt two exchanges before returning pending.
4. At `.2`, set expected from word 12 and recompute desired as `(expected & ~3ULL) | saved_value_word8`. Perform the same exchange and retain the trailing compiler barrier. Success completes. Split only the failed retry self-edge `.2 -> .2` as `source.edge.1`; copy returned word **11 -> 12 before** storing phase 1 and returning pending.
5. Phase 1 dispatches directly to `.2`. Recompute the masked replacement from the returned old word; do not reuse the earlier desired value, initial upper bits, initial volatile read or peeled exchange. Do not finish merely because the failed observation already has the requested low bits: the source still retries.
6. `.3` publishes the source's void payload zero to result word 5, stores phase 2 and returns complete. Pending leaves the result sentinel unchanged. Done re-entry has no effects; unknown phase and NULL record return invalid. The sixteen-call form is a straight-line sequence of ordinary calls to the same independently checked step, stopping on non-pending. No total retry cap is introduced. The controller's 4,096-entry diagnostic guard is never reached.

The conservative record is **13 eight-byte words / 104 bytes / seven spills**. There is no carried aggregate, saved array or source stack object.

| Word | Saved definition |
|---|---|
| 0 | Original mm-address argument |
| 1 | Requested value in low 32 bits; high 32 bits deliberately poisoned |
| 2–3 | Unused |
| 4 | Phase: 0 initial, 1 retry, 2 complete |
| 5 | Completed void payload zero; sentinel while pending |
| 6 | Captured mm address |
| 7 | Captured i32 value, stored as a zero-extended bit pattern |
| 8 | Valid value zero-extended after the source guard |
| 9 | Flags address |
| 10 | Word returned by the peeled exchange |
| 11 | Word returned by the retry exchange |
| 12 | Retry expected PHI: word 10 on first entry, word 11 after a cut |

At pending, words 11 and 12 agree and retain all 64 bits; word 10 remains the first exchange's observation. Resumption uses word 8, not the possibly poisoned upper half of word 1. [saved-state.csv](saved-state.csv), [boundaries.csv](boundaries.csv) and [transformation.csv](transformation.csv) give the exact definitions and correspondence. Private addresses are scalar encodings resolved only by checked accessors, not a product pointer-storage solution.

## Result and what it teaches

Twelve initial words cross all low-bit patterns and upper-word/sign extremes. Seven requested bit patterns, six failure counts (0/1/2/7/17/31), three interference schedules and two object placements produce 1,512 plans. Schedules either change high and low bits, complement the upper flags, or change only low bits. Every planned write differs from expected.

There are 648 valid updates and 864 invalid requests; invalid requests perform no source read, exchange or write. Native executes 6,912 exchanges, 6,264 staged writes, 648 successful source writes and 5,724 back edges. There are 108 first-attempt successes and 108 first-retry successes with no cut. In 4,176 failed observations the upper bits change; 1,590 already have the requested low bits. The final upper bits differ from the initial word in 324 cases, and 140 successful exchanges write an unchanged value. Both compiled forms preserve those actual source attempts and writes.

The controller compares full input prefixes after every pending/complete return. The report independently reconstructs all native/compiled events, final input words and 24 captured frame words per pending return. Pending counts are 5,724/216, maximum 30/1. Done/invalid re-entry, source-site/expected-value checks and pending-result preservation all pass.

The transferable compiler rule is to project the aggregate by **actual field uses**, preserve incoming-edge correspondence, and then cut scalar SSA. A representational tuple does not require a tuple in the continuation when only its old-word projection is live. A failed exchange returns the next expected word; recomputing from it preserves unrelated flags changed by another writer. Keeping the peeled first attempt also determines the exact cut count: `max(failures-1, 0)`.

Live mm ownership, typed fields/pointers, simultaneous SMP ordering and compiled runtime resumption remain open. This finite private comparison supplies no full-Linux equivalence or original WK gain. The 29,736-byte diagnostic map includes oversized input/trace capacity and is not continuation size.

[Short analysis](analysis.md), [measurements](measurements.csv), [native](native.csv), [comparisons](cases.csv), [coverage](coverage.csv), [attempts](attempts.csv), [priority](priority.csv), [context](context.csv).

Compressed raw: `results/proto-dumpable-scalar-20261014-preflight/` and `results/proto-dumpable-scalar-20261014-01/`. The first build/KVM pair passes. The initial report selected a literal `define void` prefix and missed LLVM's `dso_local`; its source/failure note are retained. Correcting only that selector completes the report without compiler or guest changes. Canonical IR/BTF/images are reused in place; raw is compressed and temporary work removed. No whole-image batch runs.

```sh
python3 experiments/proto/archive/loops/dumpable-scalar-retry-steps/run.py --out results/proto-dumpable-scalar-repeat
python3 experiments/proto/archive/loops/dumpable-scalar-retry-steps/extract.py --raw results/proto-dumpable-scalar-repeat
```
