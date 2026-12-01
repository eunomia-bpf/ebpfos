# Rebuild sparse lookup indices from captured inputs

## Question and setup

Can rebuilding pure loop-setup expressions in the blocks that use them
reduce saved state without repeating a source read or changing a retry?
The selected function is `trace_pid_list_is_set`, a sparse PID lookup.
WK STATUS's BusyBox blockers and next layer were checked first, then the
remaining worklist and existing prototype READMEs. Worklist `184705Z`
records **loop_bound on 841 overlapping paths**. Its two basic retry cuts
are [already measured](../../loops/trace-pid-verified-steps/README.md); this experiment
answers the new expression-placement question. [Selection](priority.csv).

Use the actual complete canonical Linux body. C++ LLVM code transforms it;
C++ uses libbpf's C API, while Python builds, orchestrates and reports.
Existing assembly lowering handles PAUSE, barriers and the memory bit test.
No new KOperation, native registration, kernel/product change or whole-image
batch. Separate four-vCPU, 1-GiB KVM boots run native code and JIT-compiled BPF.
The original native body runs before/after each finite writer history; an
observed native body follows that history and agrees with the final original.

The 1,594 histories vary PID boundaries, NULL lists, absent/appearing/
disappearing/replaced chunks, changed bits, 0/1/17 odd counter reads,
0/1/7 validation retries and 32-bit sequence wrap. Each compiled form uses
the same checked private objects, writer and reader. LLVM/BPF is 18.1.3/v3;
the reused image is Linux 7.1.8 #6, Clang/LLD 18.1.3, SHA256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
It contains the previously approved generic checker extensions; analyses
and budgets are unchanged. This differs from historical WK and the earlier
prototype's image. These are selected-source executions, with no original
WK admission gain or live BusyBox closure claim.

## Exact transformation for U

[shape.cpp](shape.cpp) runs the new rule **before** generic SSA demotion and
back-edge cutting. It does not remove fields after assigning the record.

1. Find the sole outer loop's unique preheader, here
   **`trace_pid_list_is_set.bb.1`**. Require an unconditional outgoing edge.
   Every nonterminator must be a safe, deterministic integer binary
   operation, integer-to-integer cast or GEP, with no memory access or
   side effect. Calls, loads, PHIs, allocation and `freeze` are excluded.
   The last matters because separate freezes could choose different values.
2. Collect uses outside that setup block. Require the setup block to
   dominate each consumer. For a PHI use, its incoming predecessor is the
   consumer insertion block. Uses on the setup block's own edge stay there.
3. At each consumer's fixed first legal insertion point, recursively copy
   only the required setup expression DAG. Cache copies within that block;
   insert dependencies before their users. Retain external SSA operands and
   exact operation types, constants, GEP types and arithmetic flags.
4. Redirect the external uses, then remove unused original setup instructions
   in reverse order; refuse the region if any original use remains. Validate
   IR. The source guard is retained: NULL list
   or unsigned PID >= 2^30 returns false before any source read. On valid
   paths the index arithmetic is defined, including its `zext nneg` facts.
5. Apply the same existing generic cut to both loops. The captured list
   pointer/PID become carried inputs; block-local expressions need no saved
   cells. Their inputs are **captured source arguments**, never newly sampled
   source memory or reloaded entry argument words during resumption.

The actual eight operations move once each into three consumer blocks:

| Block | Rebuilt expression from captured list/PID |
| --- | --- |
| `.bb.4` | `pid >> 22`, widen, original typed GEP for upper-slot address: `list + 40 + 8*(pid >> 22)` in this configured layout |
| `.bb.5` | `pid >> 14`, mask 255, widen: second-level index |
| `.bb.6` | Mask PID with 16383, widen: lower bit index; retain the original following word/bit calculations |

These operations originally ran once before the retry loops. They now run
when their lookup block executes, potentially again after a validation
retry. No operation runs during an odd-counter-only resume. No source read,
barrier, comparison, sequence check or return boundary changes.
[Exact expressions](rematerialized.csv), [record accesses](record-accesses.csv).

**Cuts and resumption:**

| Phase | Cut | What is saved and how it resumes |
| ---: | --- | --- |
| 1 | `.bb.7 -> .bb.2`, after unequal validation counter | Retain captured list/PID, sampled counters and tentative exit values; copy tentative result into the return-PHI cell before phase 1/pending. Resume with a fresh sequence read, wait for even, then rebuild indices and reload both lookup levels. Never reuse a failed attempt's positive answer. |
| 2 | `.bb.3 -> .bb.3`, when the repeated counter is still odd | Save the repeated u32 sample into the even-sequence PHI before phase 2/pending. Resume at the retained barrier and next counter read. Rebuild indices only after an even sample. The first odd read enters polling without a cut. |

Labels have the `trace_pid_list_is_set` prefix. For phase 1, the actual
predecessor copy is old **17 -> 18**, now **14 -> 15**. For phase 2 it is old
**12 -> 16**, now **9 -> 13**. The initial sequence predecessor also retains
its old **11 -> 16**, now **8 -> 13** copy. Phase 0 captures once; phase 3
is complete. Status 0 is pending, 1 complete, 2 invalid/null record.
Pending keeps the result sentinel; completed/invalid re-entry changes no byte.
There is no retry cap; the controller guard reports failure rather than
shortening source work. [Exact boundary stores/loads](boundaries.csv).

**Saved state:** the original 20 words / 160 bytes become **17 words /
136 bytes**, with fourteen saved source cells reduced to eleven:

| Original word | New word | Value |
| --- | --- | --- |
| 0–5 | 0–5 | Entry list/PID, two unused words, phase, completed Boolean/result sentinel |
| 6–7 | 6–7 | Captured list pointer / full u32 PID |
| 8–10 | Removed | Upper-slot address / second-level index / low-bit index |
| 11–12 | 8–9 | Initial / repeated u32 sequence samples |
| 13–15 | 10–12 | Upper chunk / lower chunk / selected bit result |
| 16–18 | 13–15 | Even-sequence / tentative-result / return PHIs |
| 19 | 16 | Even-sequence cross-block reload |

Pointer bits and scalar values retain the existing full-word representation;
this is not live typed-pointer authority. Unused backing words remain zero.
[Complete layout](saved-state.csv), [every store](record-stores.csv).

## Result

| Form | Processed instructions | BPF slots | JIT bytes | Record bytes |
| --- | ---: | ---: | ---: | ---: |
| Uncut | Refuses: infinite loop at 39; 202 processed | — | — | 48 |
| Saved derived indices | 1,771 | 471 | 2,181 | 160 |
| Rebuilt derived indices | 1,765 | 465 | 2,131 | 136 |

Both transformed steps/readers have named independent checks at the unchanged
**1,000,000** processed limit. IR record load/store sites fall **29/22 ->
25/19**; both retain six reader sites and six source barrier sites. Total/
peak states stay 81/67. The step uses zero backend stack; its reader uses
80 bytes, unchanged. The fixed diagnostic map stays 115,840 bytes; no actual
map-allocation saving is claimed. [Measurements](measurements.csv), [stack](stack.csv).

**1,594 native histories / 3,188 stable original calls / 3,188 BPF comparisons,
zero errors.** All 124,124 compiled reads preserve native order/values, final
input bytes and writer state. Each form retains 35,470 pending returns:
4,238 validation retries and 31,232 odd polls, maximum 135 per history.
All **74,128 returned records** match independent source-based models of all
128 backing words and sixteen controls. All **37,064 corresponding records**
also agree after removing the three derived fields from the old layout.
The model follows native source reads and predecessor stores, not emitted IR.
[Record audit](record-audit.csv), [native histories](native-histories.csv).

A separate BPF-only permanent-odd control stays pending for 64 entries / 65
reads in each form and preserves the result sentinel. Its progress is a
bounded diagnostic; no terminating native answer or general liveness proof
is claimed. [Control](permanent-odd.csv).

## What it teaches

Save stable inputs rather than every cheap derived address/index when the
same pure expression can be rebuilt locally. Here that removes 24 record
bytes and modestly reduces code/proof work while preserving both retries.
It can repeat arithmetic during retries; no runtime-cycle gain is measured.
The existing loop cut already supplied admission, so no new admission is
credited to expression placement.

General source-object typing/lifetime, writer synchronization, private-state
alias/effect inference and compiled runtime resumption remain open. Finite
histories support preservation for these fixtures, not a proof of all source
behaviors. [Short analysis](analysis.md), [attempts](attempts.csv), [code controls](code-control.csv).

```sh
python3 experiments/proto/archive/native-abi/pid-lookup-rematerialized-indices/run.py --out results/<fresh-run>
python3 experiments/proto/archive/native-abi/pid-lookup-rematerialized-indices/extract.py --raw results/<fresh-run>
```

Compressed raw: `results/proto-pid-rematerialize-20261014-{preflight,preflight-02,01,preflight-03}/`.
The first KVM pair and source-state report pass. Final eligibility is narrowed
to deterministic operations; a final host preparation emits byte-identical
native/BPF executable sections to the KVM inputs. Canonical IR, BTF and images
remain in place. Selected workspaces are removed; no workstream build tree is created.
