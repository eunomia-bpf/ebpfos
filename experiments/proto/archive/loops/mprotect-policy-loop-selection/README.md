# Select a scan policy before choosing its saved loop

## Question

For `mprotect_folio_pte_batch`, does selecting its comparison policy once,
before entering a specialized loop, reduce verifier work compared with
carrying policy predicates across the ordinary back-edge cut?

WK STATUS's BusyBox blockers/next layer and the existing prototype READMEs
were checked first. WK `184705Z` records a complexity stop on six overlapping
BusyBox paths; this is selection evidence, not a newly measured original
admission. The [earlier scan prototype](../mprotect-pte-verified-steps/README.md)
already measured one generic cut. That is the control here. The new question
is policy selection, duplicated loops and preserving that selection on resume.

## Setup

The complete canonical Linux body and actual `vmemmap_base` definition are
extracted in place. The source already contains the inlined folio/PTE scan.
C++ transforms LLVM and uses libbpf's C API; Python only orchestrates/reports.
No installed page table is changed. Original native source and BPF execute
in separate four-vCPU KVM boots on private folio/PTE data.

The original native body and an observed clone agree with an independent
PFN/permission model. The compiled forms use the earlier checked nofault
reader; the private global mapping and READ_ONCE scratch placement remain
explicit fixture bindings. They grant no live folio or page-table authority.

There are 2,806 cases: the earlier 2,686 requests plus 120 active scans with
unused flag bits set, including high bits. They cover NULL/small/large folios,
PTE-page ends, folio ends, counts through 512, high PFNs, PROT_NONE's inverted
PFN representation, and young/dirty/saved-dirty/write/permission/PFN/NX changes.
Twelve large zero-extent requests remain separate invalid-caller diagnostics.

After **every pending return**, the controller changes the staged initial
flags slot, cycling flips of used bits 1, 4 and 5. The source flags argument
was passed by value; both forms must retain that original value's meaning.
The staged slot is fixture argument transport, not a mutable source field.
The actual folio/PTE input bytes stay unchanged.

The reused image is Linux 7.1.8 #6, LLVM/LLD 18.1.3, SHA-256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
It includes the already approved generic checker extensions. Verifier/JIT
analyses and budgets remain unchanged; this differs from historical full WK
and latest scoped WK images. There is no live `mprotect` or BusyBox execution.

## Exact transformation for U

1. Inspect every use of the source flags argument. Require direct integer
   ANDs with constant masks; refuse other uses. The union of the actual
   masks is **5**, from masks 1 and 4. Thus every 32-bit argument has the
   same source behavior as one of 0, 1, 4 or 5. This follows from consumed
   IR uses, not enum spelling or tested flag values. The prototype refuses
   a changed mask set rather than guessing a new policy.
2. Capture the original arguments once, including flags from staged
   `control[7]`. Branch on `flags & 5` before the source prefix. Clone the
   complete source body for each value, replacing only its flags formal with
   that constant. Clone the same private global mapping too. Each initial
   path executes exactly one original prefix; the other copies do not run.
3. Apply ordinary InstCombine/SCCP/SimplifyCFG cleanup. The per-PTE policy
   selects become fixed masks or fixed dirty-bit conversion. Preserve data-
   dependent PFN inversion, all volatile reads, comparison/extent exits and
   the READ_ONCE volatile scratch store. This is the measured complete
   specialization recipe; cleanup alone is not an isolated control.
4. Reuse the unchanged conservative SSA/PHI cut. Four mutually exclusive
   loops now have separate resume headers. **The phase identifies the saved
   policy on resume.** Do not reread staged flags or select a different
   version after a pending return. LLVM's loop order determines phase IDs;
   the controller consumes the emitted mapping, not clone insertion order.

Variants: 0 generic uncut; 1 generic one-step control; 2 policy-selected
one-step form. Variant 2 means one iteration per invocation, not two calls.
No source bound, iteration cap, new primitive or state packing is added.

**Cut position:** each version cuts only its taken
`mprotect_folio_pte_batch.bb.7.policy.P -> bb.6.policy.P` edge. The current
PTE has been read into the volatile scratch and matched against the expected
normalized PTE. Then advance the expected PFN and count. Cut only when the
incremented count has not reached the clipped extent. A mismatch or the
last matching PTE completes through its original exit.

Before pending, save the address of the just-read PTE, the expected PTE for
the next comparison, and the incremented count into header PHIs. Also retain
the clipped extent in its conservative exit-PHI slot. Source and PHI stores
precede the phase store and pending status 0. Exact copies are:

| Policy | Phase | Address copy | Expected-PTE copy | Count copy | Exit extent |
| --- | ---: | --- | --- | --- | --- |
| 5 | 1 | 47→68 | 48→69 | 49→70 | 45→71 |
| 4 | 2 | 37→63 | 38→64 | 39→65 | 35→66 |
| 1 | 3 | 27→58 | 28→59 | 29→60 | 25→61 |
| 0 | 4 | 17→52 | 18→53 | 19→54 | 15→55 |

**Resume:** branch directly to that policy's `.bb.6` header. Load its saved
address/expected/count; read the following PTE at saved address + 8. Retain
the original extent. Do not repeat the folio checks, base/order reads, initial
PTE normalization or flags selection. The advanced expected PTE retains the
source's ordinary/inverted PFN direction. A dirty representation remains
policy-dependent: ignoring write permission transfers hardware dirty to saved
dirty, while respecting write compares their original representations.

**Record: 80 eight-byte words / 640 bytes, 74 spills.** Source i32 values are
saved as zero-extended bits and truncated on use. This is the existing all-
cross-block spill layout, not minimum live state. It allocates separate cells
for mutually exclusive versions; the fixed backing frame reserves 512 words.

| Words | Meaning |
| --- | --- |
| 0–3 | Private input base, folio pointer, first PTE pointer, initial PTE bits |
| 4–5 | Phase and result/sentinel |
| 6–10 | Captured folio bits/pointer, PTE pointer, initial PTE, maximum count |
| 11–20 | Policy 0 values described below |
| 21–30 | Policy 1 values |
| 31–40 | Policy 4 values |
| 41–50 | Policy 5 values |
| 51–55 | Policy 0 PHIs: folio size, PTE address, expected PTE, count, exit count |
| 56 | Shared returned-count PHI |
| 57–61 | Policy 1 PHIs, same order |
| 62–66 | Policy 4 PHIs, same order |
| 67–71 | Policy 5 PHIs, same order |
| 72–79 | Each policy's count/expected-PTE cross-block reloads, in 0/1/4/5 order |

Each ten-word policy group holds: unsigned maximum; folio PFN; folio page
count; initial non-present predicate; clipped extent; initial normalized
expected PTE; just-read PTE address; advanced expected PTE; incremented count;
final minimum count. Only the selected group's body and PHIs execute. Inactive
cells remain initialized zero in this fixture. The phase itself carries the
policy; there is no separate resumed flags sample.

The generic control keeps its original 31-word/248-byte record. Its single
`.bb.7 -> bb.6` cut copies address 19→24, expected PTE 20→25, count 21→26,
and extent 15→27 before phase 1/pending. It resumes the same following-PTE
read with saved dynamic policy predicates. [saved-state.csv](saved-state.csv)
and [boundaries.csv](boundaries.csv) map every definition/copy in both forms.

Phase 0 captures and selects once. Completion publishes count in word 5 and
returns complete (1), with phase 5 for selected loops or phase 2 for control.
Done re-entry is unchanged complete; NULL/invalid phase is unchanged invalid
(2). Staged extent/global/flags use control words 4/5/7. The source volatile
temporary occupies control word 6, directly addressed rather than spilled as
an integer pointer. No total source-work limit is introduced.

## Result

| Form | Verifier work | BPF slots | JIT bytes | Record | Pending returns |
| --- | ---: | ---: | ---: | ---: | ---: |
| Generic uncut | Rejects: 8,193 jumps; 351,946 work | — | — | — | — |
| Generic cut | 454 | 313 | 1,561 | 248 B | 49,812 |
| Select policy, then cut | 1,111 | 701 | 3,614 | 640 B | 49,812 |

The work limit is 1,000,000. Both steps, the nofault reader and the global-
value observer receive named independent checks. Work includes the entire
loaded program. The fixed map is 40,960 bytes in both forms. No timing claim
is made. The selected recipe increases work by 657, code by 388 slots and
2,053 JIT bytes, and record size by 392 bytes, with unchanged pending count.

All **2,806 original cases / 5,612 compiled comparisons match**, zero errors.
The independent report reconstructs every one of 123,142 compiled reads and
every 8,192-byte input image. At all 49,812 selected-form pending returns it
checks **all 512 captured words**, all input bytes, all eight control words,
the volatile scratch and the retained policy. Control records get argument/
phase/sentinel/tail, control-word and full input/prefix checks; their spills
are not fully modeled. All 99,624 staged-policy changes preserve results and
read histories. Done/invalid re-entry passes. Coverage includes 80 active
high-flag cases, 12 high-PFN cases, both PFN directions and all four policies.

## What it teaches

Initial argument selection must survive as a specific resume header, even
if argument staging later changes. Source masks justify discarding unused
flag bits. Here the ordinary cut already makes one iteration cheap; duplicating
four source paths and conservative records makes total proof work and storage
worse. U should retain the single dynamic-policy loop for this shape unless a
different layout or proof cost demonstrates a benefit. This prototype measures
the negative result rather than claiming an admission gain.

Live folio/PTE bounds, page-table locks, pointer authority, concurrency and
runtime resumption remain open. No original WK admission, BusyBox closure,
product change, new native/KOperation, checker/budget change or whole-image run.

[Analysis](analysis.md), [measurements](measurements.csv), [policies](policies.csv),
[audit](audit.csv), [coverage](coverage.csv), [cases](cases.csv).
Raw is compressed under `results/proto-mprotect-policy-20261014-inspect/`,
`-preflight/`, `-preflight-02/`, `-01/`, `-02/`. Canonical IR/BTF/images are
never copied; temporary work is removed.

```sh
python3 experiments/proto/archive/loops/mprotect-policy-loop-selection/run.py --out results/<fresh>
python3 experiments/proto/archive/loops/mprotect-policy-loop-selection/extract.py --raw results/<fresh>
```
