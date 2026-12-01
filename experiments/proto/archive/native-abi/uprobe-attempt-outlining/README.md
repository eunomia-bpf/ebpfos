# Outline one atomic attempt in uprobe reference acquisition

## Question

After cutting `try_get_uprobe`'s retry back edge, does moving its wrapping
increment and compare/exchange attempt into a separately verified function
reduce proof work while preserving the expected word and returned object pointer?

WK STATUS's BusyBox blockers and the existing prototype READMEs were checked
first. Completed BusyBox worklist `184705Z` records this complete function as
`verifier_limit`, on **841 overlapping paths**. It has no measured prototype;
the retained earlier extraction was source inspection only. The earlier
[reference-count experiment](../../../../../archive/experiments/proto/archive/loops/refcount-outlined-tail/README.md) measures
outlining the **exit tail**, and the earlier kobject experiment measures the
acquisition-loop cut. Those are controls, not repeated new questions here.
`try_get_uprobe` has no row in the latest completed scoped `003254Z` table;
this historical selection predicts no current WK admission gain.

## Setup

Use the complete selected canonical Linux LLVM body, retained as
`results/proto-refcount-source-20261014-preflight/try_get_uprobe.bc.gz`.
The source is `kernel/kernel/events/uprobes.c`; its inlined reference helper
retains a volatile initial read, actual LOCK CMPXCHG32 and conditional
volatile saturation store. C++ [shape.cpp](shape.cpp) performs all IR changes;
[control.cpp](control.cpp) uses libbpf's C API. Python orchestrates and reports.
Canonical IR, BTF and images stay in place; no product code changes.

Separate real four-vCPU, 1-GiB KVM guests run the original native function and
the verifier/JIT forms. The native function retains its original instructions,
with an external C calling convention and a zero-instruction exchange label.
Ptrace places interfering writes immediately before that actual instruction
and checks the expected operand. An observation clone retains the actual
native memory operations and matches an independent event/arithmetic model.
The compiled form uses the existing MC lowering and checked private bindings
of standard BPF i32 compare/exchange and memory accesses. No new operation or
native registration is added.

There are **540 fixtures**: ten initial counts including zero, sign boundaries,
saturation and wrapping values; 0/1/2/7/17/31 planned failures; three writer
schedules; and parent objects at offsets 0/8/128 in 1,024 bytes of decoy storage.
The count is at **parent + 24**, as the actual source layout requires. Returns
are checked as NULL or that exact parent pointer, normalized by allocation
offset between guests. The test checks all input bytes, ordered accesses,
expected/desired/observed counts and every pending record. Interference is
staged deterministically, not simultaneous SMP.

LLVM/BPF is **18.1.3**, target **v3**. Actual image: Linux **7.1.8 #6**,
Clang/LLD 18.1.3, SHA-256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
This is the existing WK `093522Z` image with the approved generic checker
extensions; it differs from the historical full-run and current scoped images.
The verifier analyses and **1,000,000** processed-instruction limit are unchanged.

## Result

| Form | Admission | Verifier work | BPF slots | JIT bytes | Pending returns |
| --- | --- | ---: | ---: | ---: | ---: |
| Uncut complete body | Infinite loop at instruction 17 | 41 | — | — | — |
| One step, inline attempt | Accepted | 748 | 483 | 2,391 | 4,563 |
| One step, outlined attempt | Accepted | 751 | 486 | 2,415 | 4,563 |
| Sixteen calls, outlined attempt | Accepted | 799 | 549 | 2,693 | 162 |

All **540 native originals / 1,620 compiled comparisons pass**, zero errors.
The report independently reconstructs **76,257 compiled events**, all final
1,024-byte input images and **9,288 pending snapshots** of 32 words, covering
all thirteen saved words and nineteen unused words. Done/invalid re-entry
checks the full fixture unchanged. Each accepted log independently checks the
step; the outlined variants also independently check `uprobe_attempt`.
The record is **104 bytes**, unchanged by outlining. Full diagnostic map
storage is 14,368 bytes, including inputs and traces, not the record size.

Native coverage includes 54 initial-zero exits, 135 failed-observation-zero
exits, 351 successful parent-pointer returns, 120 saturation stores, 24
successful increments crossing the sign bit and 12 wrapping to zero.
There are 5,049 exchanges and 4,698 interfering writes. The first KVM pair
and independent report pass; there is no admission retry or source cap.

## Exact transformation for U

The canonical failed-observation block `%11` (`uprobe.bb.2`) branches to
`.preheader` (`uprobe.bb.1`) only after the exchange failed and its returned
old word was nonzero. Split **only that edge**. Its generated `source.edge.1`
records the taken source edge, copies **word 9 to word 10**, sets phase 1 and
returns pending (0). Resume directly at the attempt header: expected is word
10, desired is `expected + 1` modulo 2^32, and the address is word 7. Do not
repeat the initial volatile read, exchange or failed-zero decision.

| Words | Saved meaning |
| --- | --- |
| 0 / 1–3 | Entry parent pointer / unused |
| 4 / 5 | Phase / full returned parent-pointer bits or NULL; sentinel while pending |
| 6 / 7 | Captured parent pointer / its distinct interior count address, parent + 24 |
| 8 / 9 | Initial volatile i32 count / latest observed i32 count |
| 10 | Expected-word PHI: initial word 8 or failed word 9 copied before the cut |
| 11 / 12 | Exit-selected old word / the generic demotion's tail reload spill |

Every source i32 is zero-extended into its eight-byte cell and truncated on
reload. Source zero exits and successful exchanges remain ordinary forward
exits. Saturation tests the source `old | (old + 1)` sign and conditionally
stores `0xc0000000` at the interior count address. The return then selects the
**parent pointer**, not that count address, when selected old is nonzero.
Store the result in word 5, phase 2, and return complete (1). Phase 2 is
unchanged complete; invalid phases or NULL records return invalid (2).

The outlined variant extracts only the pure operand DAG and one existing
`probe_cas` call into **`i64 uprobe_attempt(i64 count_address, i32 expected)`**.
It clones the wrapping i32 add and zero extensions, performs the same exchange
and returns its observed word. The caller retains its i32 truncation, success
comparison, failed-zero test, exit tail and both source memory-clobber barriers.
The pure wrapping add moves across the leading barrier; no source memory
access does. No loop, source load, saturation write or parent pointer enters
the helper. It is a global `noinline` function with matching BTF/debug types,
checked for arbitrary arguments under the fixture's checked scalar-address
contract. The same back-edge cut and record follow either form.

The sixteen-call wrapper contains ordinary calls and stops on the first
non-pending return. It limits work per entry, not total source retries.
The controller's call guard is diagnostic only; no case reaches it.

## What it teaches

The cut makes this complete pointer-returning reference acquisition finite
for the verifier, while retaining the parent's identity across count retries.
Outlining its tiny exchange attempt provides **no proof saving**: work rises
748→751 and JIT size 2,391→2,415 bytes. Keep the attempt inline here. Larger
atomic regions require their own evidence; this is not a universal rule.

Private scalar-address bindings establish the tested control flow and effects,
not typed live uprobe authority, RCU/reference lifetime or legal kernel-context
re-entry. These are selected source executions, not BusyBox execution,
replacement or boot. Current original-root admission gain is zero established;
WK must measure any integration. No checker change, new KOperation, product
rule, whole-image run or workstream build tree is introduced.

[Short analysis](analysis.md), [measurements](measurements.csv),
[boundaries](boundaries.csv), [saved state](saved-state.csv),
[outlining](outlining.csv), [coverage](coverage.csv), [comparisons](cases.csv).
Compressed raw: `results/proto-uprobe-attempt-20261015-01/`.

```sh
python3 experiments/proto/archive/native-abi/uprobe-attempt-outlining/run.py --out results/<fresh-run>
python3 experiments/proto/archive/native-abi/uprobe-attempt-outlining/extract.py --raw results/<fresh-run>
```
