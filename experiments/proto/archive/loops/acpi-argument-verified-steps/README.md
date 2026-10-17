# A bounded loop versus repeated calls for an ACPI argument walk

## Question

Can a bounded loop around the saved Linux `acpi_ps_get_arg` body execute
sixteen link advances with less code or verifier work than sixteen ordinary
calls of its separately verified step? Does a budget of 64 still admit?

WK `221458Z` lists this complete body as `verifier_limit` on 841 overlapping
BusyBox closures. Current STATUS blockers/next layer, the older worklist and
all 630 existing prototype READMEs were checked first. The earlier
[prototype](../../../acpi-argument-local-prefix-boundary/README.md) stopped during
construction, but [U's later repair](../../../../u-imports/prefix-locals-20261013.md)
already measured admission and 15,920 compiled/native comparisons. **That
repair is a control, not this experiment's new question.** This experiment
measures a generated bounded loop in place of repeated global-function calls.
It adds no product rule or original-admission credit.

## Setup

C++ transforms the complete canonical Linux body, retaining its stack
bookkeeping, short/extended opcode lookup, class/flag exits, linked-list head
and next-link reads, and unsigned i32 index. U's unchanged landed
`prefixLocal` predicate preserves the original eight-byte object separately
from value spills. Its complete lifetime ends before the sole source loop;
all address observations remain on the initial path. No new predicate,
native entry, assembly implementation or KOperation is added.

The selected source has three mutable bookkeeping globals, two index tables,
131 opcode records and the records' constant names. The final extraction
retains all 136 dependent globals. Native code uses the original immutable
tables and original instructions, with mutable globals backed privately.
An observed native clone retains actual loads/stores and supplies an event
history after matching the original. Compiled code uses checked private byte
accessors with the same object offsets and source table bytes. Unused name
pointers in the private record table are zero; the selected body never reads
them. Every source read address/value is compared.

There are 5,064 cases: all 256 short opcodes, 137 valid extended-family values,
five invalid-family/boundary values, lists of 0/1/7 nodes and indices
0/1/7/UINT_MAX; plus four argument-bearing opcodes with 2/17/31/64/255/511
nodes, six boundary indices and forward/reversed placement. The source's
argument-length byte is unrelated to actual list length. All records poison
the upper 32 argument bits, checking source i32 truncation. Four stack/nesting
settings include both minimum-update branches and unsigned extremes.

Original and compiled code run in separate real four-vCPU KVM boots using
WK `093522Z`'s existing image: Linux 7.1.8 #6, LLVM/LLD 18.1.3, SHA-256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
It contains the already approved generic typed-pointer/global-function
extensions. Normal verifier analyses, budgets and JIT are unchanged; this
is not a pristine upstream image or the historical full-run image. Native
execution is of the extracted Linux body in a guest process, not live ACPI
kernel objects or an executed BusyBox closure.

## Exact compiler shape for U

The original `.preheader` is `argument.bb.10`. Its source PHIs hold the
current argument and remaining i32 index. An iteration first decrements the
index, then reads that argument's next pointer. It returns the next pointer
when the decremented index is zero or the next pointer is NULL. Only a non-NULL
next pointer with a nonzero remaining index takes the self-edge.

1. Split that taken self-edge as `source.edge.1`. Preserve the decrement,
   next-link read, source exit choice and edge observation. Copy next pointer
   word 14 into cursor-PHI word 18 and remaining word 13 into index-PHI word 19
   **before** writing phase 1. The exit PHI in word 20 also already receives
   the next pointer before this edge. A normal one-step form then returns
   pending (0).
2. Initial phase 0 executes the stack prefix, opcode tables and class/flag
   gates once. Unknown class or absent argument flag returns NULL without a
   head read. With arguments, index zero returns the head without a next-link
   read; an empty head returns NULL. The lifetime end precedes these gates.
3. Phase 1 resumes at `argument.bb.10`, using saved words 18/19. Decrement
   this saved index and read the saved argument's next field at offset 24.
   Do not repeat bookkeeping, metadata selection, the head read or a previous
   link read. NULL and zero-index completion remain in the current invocation.
4. For the new form, add an **i32 SSA counter** at `resume.dispatch`, initially
   zero from `resume.guard`. At the generated pending block, after saving
   phase 1, compute `next_counter = counter + 1`. If it is below constant
   budget K (16 or 64), branch directly back to `resume.dispatch`, with that
   counter as its PHI input. Otherwise return pending from `budget.pending`.
   This is a real, visible bounded BPF loop. The counter is not spilled into
   the record and resets on each invocation. Source completion/invalid returns
   bypass this budget edge. The original source self-edge stays cut.
5. Thus one invocation performs at most K source link advances. A terminal
   advance within that budget returns complete immediately. Pending after K
   taken source edges leaves the exact next cursor/index already saved. There
   is no total list-length/index cap, nor an invented finite bound on all calls.
   A source index of UINT_MAX still stops at the actual NULL link in finite
   fixture lists. The controller's 4,096-entry guard is diagnostic only.
6. Completion copies the exact argument pointer or NULL to word 5, sets phase
   2 and returns complete (1). Pending preserves the result sentinel. Phase 2
   re-entry returns unchanged complete; phase 99 returns unchanged invalid (2).
   The original source allocation remains at the physical function entry;
   its address is never substituted with a saved-record address.

All forms retain the same conservative **22-word / 176-byte record**, with
16 demoted values and one separate eight-byte source stack object. The bounded
loop adds no persistent state. Source i16/i32 values are zero-extended in
record words and truncated back on use. The fixture reserves 128 frame words;
record size is not its total map size.

| Word | Saved value |
| --- | --- |
| 0–1 | Parse-object argument and index bits, including upper-word poison |
| 2–3 | Unused |
| 4–5 | Phase and completed pointer/NULL result |
| 6–10 | Captured object/index, prefix nesting, opcode, extended low byte |
| 11–14 | Computed opcode record, initial head, decremented index, next pointer |
| 15–17 | Short/extended index/table PHIs and opcode-record PHI |
| 18–19 | Current-argument and remaining-index PHIs used on resume |
| 20–21 | Exit-pointer PHI and cross-block opcode-record reload |

[saved-state.csv](saved-state.csv) maps every definition;
[boundaries.csv](boundaries.csv) specifies predecessor copies. Every captured
64-word pending record is checked, including unused words. Private pointer
values grant no live typed-pointer, write or lifetime authority.

Variant IDs: 0 = uncut; 1 = one step; 16 = sixteen ordinary calls;
17 = bounded loop with K=16; 65 = bounded loop with K=64. The last two IDs
are labels, not their budgets. The ordinary-call group stops on the first
non-pending result. The bounded form has one step function and one generated
loop; it does not call the step recursively or use a custom interpreter.

## Result and what it teaches

| Form | Processed instructions | BPF slots | JIT bytes | Pending returns |
| --- | ---: | ---: | ---: | ---: |
| Uncut | rejects at 8,193 jumps; 131,002 | — | — | — |
| One step | 625 | 408 | 2,111 | 29,360 |
| Sixteen ordinary calls | 671 | 471 | 2,389 | 1,624 |
| Bounded loop, K=16 | 3,576 | 417 | 2,171 | 1,624 |
| Bounded loop, K=64 | 13,406 | 417 | 2,171 | 320 |

All logs retain the 1,000,000-instruction work limit. Work counts measure the
checker, not workload speed. No execution-time comparison is claimed.

5,064 native originals and 20,256 compiled comparisons match with zero errors.
Each compiled form reproduces 98,992 events and the full 71,168-byte final
input. The independent report audits all 395,968 compiled events and 32,928
pending records. One-step / sixteen-call / bounded-16 / bounded-64 pending
counts are 29,360 / 1,624 / 1,624 / 320, with maxima 510 / 31 / 31 / 7.
Completion/invalid re-entry, unchanged input prefixes, stack-update stability,
source pointer returns and pending result sentinels pass.

Native coverage includes 504 selected arguments, 4,560 NULL results, 30,320
next-link reads and 29,360 source back edges. There are 144 reversed lists,
48 lists of 511 nodes and 2,532 actual lowest-stack updates. The opcode prefix
runs once per source call; no repeated prefix is hidden by final-value checks.
Stored stack addresses remain opaque observations, tested at 0/all-ones
thresholds rather than asserted numerically equal across guests.

The bounded-16 form saves 54 BPF slots and 218 JIT bytes versus the
sixteen-call form, while verifier work increases from 671 to 3,576. Budget 64
keeps that same code size but raises work to 13,406. U can preserve a local
counter in SSA while keeping source cursor/index values in the record, but
should select the budget using actual checker work as well as code size.
The unchanged private access helpers have identical executable instructions
across controls and bounded forms. There is no measured runtime-speed ranking.

This is a compiler-shape comparison on private objects. It does not resolve
live pointer ownership, stack-pointer lifetime across real re-entry, ACPI
locking/context, simultaneous mutation or compiled runtime scheduling. The
source index provides a finite upper bound in principle, but no unrestricted
original-loop admission or source-global bound recovery is claimed. Original
and BusyBox closure admission/replacement credit remains zero.

[Analysis](analysis.md), [measurements](measurements.csv),
[coverage](coverage.csv), [native](native.csv), [cases](cases.csv),
[attempts](attempts.csv) and [code comparison](code-comparison.csv) retain scope.
Raw outputs are compressed; histories are also compressed inside the guests
to keep full-image evidence within 1 GiB. Canonical IR/BTF/images are reused
in place. Only the selected body is compiled; WK retains the full run.

Fresh reproduction uses the retained small extraction by default:

```sh
python3 experiments/proto/archive/loops/acpi-argument-verified-steps/run.py --out results/<fresh>
python3 experiments/proto/archive/loops/acpi-argument-verified-steps/extract.py --raw results/<fresh>
```

The measured split run is audited with:

```sh
python3 experiments/proto/archive/loops/acpi-argument-verified-steps/extract.py --raw results/proto-acpi-argument-steps-20261014-02 --compiled-raw results/proto-acpi-argument-steps-20261014-04 --fused-raw results/proto-acpi-argument-steps-20261014-06
```

`fused.py --raw <completed-native-build> --out <fresh>` reuses that exact
native object/oracle for only the two bounded forms. `retry.py` records the
historical controls' transport retry. Python is orchestration/reporting only;
C++ performs every IR transformation and controls libbpf's C API.
