# Save the return-value spill once at each step boundary

## Question

Can predecessor stores to a private return-value spill move to the step's
pending and completion boundaries, while preserving every returned record?

WK STATUS's current BusyBox blockers and next layer were checked first,
then the remaining worklist and existing prototype READMEs. WK `184705Z`
records `strnchr` as `verifier_limit` on 841 overlapping BusyBox paths.
The [generic cut](../strnchr-verified-steps/README.md) and
[local SSA reads](../strnchr-local-spill-values/README.md) are already measured.
The latter deliberately retains all original stores. This new question
changes only where a repeatedly assigned return spill is written. Both
controls already use the same per-entry SSA values and phase-specific loads.
[Selection](priority.csv).

## Setup

C++ LLVM transformations use the actual complete canonical Linux `strnchr`
body. There are no source callees, globals or assembly to replace. The
native controller calls the original body and a source-byte observation
clone in one KVM boot. Another KVM boot independently admits and executes
both BPF forms through libbpf and the kernel JIT. Python only orchestrates
and reports. No product compiler change or KOperation is added.

The 1,004 fixtures cover counts 0–2,049 and full-width counts through
`UINT64_MAX` with early matches/terminators, varied starting offsets, every
target byte, negative/wide integer targets, matching NUL, NUL before a later
match and count exhaustion. Read sequences, input bytes, pending results,
done/invalid re-entry and every saved word are checked against source-based
models. The diagnostic guard reports failure if a fixture does not finish;
it supplies no semantic count limit.

LLVM/BPF is 18.1.3/v3. Both separate four-vCPU/1-GiB KVM guests use Linux
7.1.8 #6, Ubuntu Clang/LLD 18.1.3, SHA256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
This borrowed image includes the approved generic typed-store/global-argument
extensions; verifier analyses and budgets are unchanged. These are private
buffer executions, not a live BusyBox call or compiled-kernel boot.

## Exact transformation for U

Required property: the saved record is compiler-owned, exclusive to this
active step and disjoint from source memory and all callee effects. Its
ordinary scalar stores are unobservable until the step returns. The checked
reader only reads separate input bytes and updates trace/control storage;
it cannot observe or modify this record. A general compiler must establish
that ownership and effect property before moving stores. Independent memory
safety verification alone does not establish it.

First apply the existing generic cut and per-entry SSA load forwarding.
Both forms retain all 17 words / 136 bytes and reload only target byte word
9, header pointer word 13 and full header count word 14 on phase 1.

Then C++ [shape.cpp](shape.cpp) performs this narrow store-sinking rule:

1. Find active return blocks that publish phase word 4. Already-done, NULL
   and invalid-phase returns have no publication store and are excluded.
2. Consider saved fields 6 onward with at least two ordinary i64 stores.
   Require every field-address use to be such a store: no loads, escape,
   volatile access or atomic access. Loads have already become SSA values.
3. Reject definitions inside publication blocks. For every publication,
   walk predecessors in the acyclic cut graph: either this block stores the
   field or every predecessor must already have stored it. Reject a path
   reaching entry without a definition. This requires a definite definition
   on every active path, rather than a default value or a dirty flag.
4. Replace predecessor record stores with assignments to a temporary local.
   At each active boundary, load its current local value and store it into
   the original physical word, **before the first result/phase store**.
   Promote the temporary with LLVM `PromoteMemToReg`; its source values and
   joins become SSA. Retain all other physical record stores in place.
5. Restore matching debug/BTF information for the unchanged record and
   validate LLVM IR. No source operation or back edge is added or removed.

Only **word 15**, the pointer-return PHI spill, qualifies here:

| Original predecessor | Old word-15 assignment | Replacement |
|---|---|---|
| `strnchr.bb.1`, header | NULL, including the zero-count path | Retain NULL in SSA |
| `strnchr.bb.2`, byte test | Current pointer, even on its nonmatching arm | Retain current pointer in SSA |
| `strnchr.bb.3`, nonmatching-byte path | NULL, on both NUL exit and continuation | Retain NULL in SSA |

| Active boundary | New physical word-15 store | Following publication |
|---|---|---|
| Existing `pending` block | NULL | Phase word 4 = 1; return pending (0) |
| `strnchr.bb.4`, completion join | Current pointer on match, NULL on count/NUL failure | Write result word 5, phase word 4 = 2; return done (1) |

[publication-stores.csv](publication-stores.csv) and
[record-stores.csv](record-stores.csv) record all moved and retained sites.
At a pending return the saved word remains NULL, exactly as before; the
pointer written temporarily on a failed comparison is no longer stored.
At completion the new store uses the original predecessor-selected value.
No entry needs word 15 as an incoming value; other saved words retain their
original positions and definitions.

**Cut and resumption:** retain exactly `strnchr.bb.3 -> strnchr.bb.1`, after
a nonmatching, non-NUL byte and the source pointer increment. Keep the
original copies **12 -> 13** (next pointer) and **10 -> 14** (decremented
count) before pending. Word 15 is now committed in `pending`, immediately
before phase 1. Resume through `reload.phase.1`, load words 9/13/14 once,
and execute the original header. Do not replay argument capture or the
previous byte read. The zero-count source guard and wrapping decrement
remain intact, including a final pending zero-count state followed by an
empty completion entry.

| Word | Retained contents |
|---:|---|
| 0 / 1 / 2 | Original pointer bits / full count / integer target bits |
| 3 | Unused |
| 4 / 5 | Phase / result or pending sentinel |
| 6 / 7 / 8 / 9 | Captured pointer / count / target as u32 / target as u8 |
| 10 / 11 / 12 | Decremented count / last byte / advanced pointer |
| 13 / 14 | Header pointer/count PHIs |
| 15 | Return PHI: final value committed at the active boundary |
| 16 | Current header-pointer reload spill |

All cells remain 64 bits; source conversions are unchanged. The fixture
backs the record with 128 words; words 17–127 stay zero. Phase 0 starts,
1 resumes and 2 completes. Already-complete re-entry returns 1 unchanged;
NULL/invalid phase returns 2. Pending leaves result word 5 at its sentinel.
[Saved definitions](saved-state.csv), [source values](source-values.csv),
[incoming fields](incoming-cells.csv) and [boundary copies](boundaries.csv).

## Result

| Form | Processed instructions | BPF slots | JIT bytes | IR record loads / stores | Emitted word-15 store sites |
|---|---:|---:|---:|---:|---:|
| Uncut | Rejects: 8,193 jumps; 61,461 processed | — | — | — | — |
| Local SSA, predecessor stores | 112 | 97 | 516 | 7 / 18 | 3 |
| Local SSA, boundary stores | 112 | 97 | 514 | 7 / 17 | 2 |

Both steps and readers receive actual named independent verification; the
processed limit remains 1,000,000. Both retain eight total/peak verifier
states, zero backend stack bytes, a 136-byte record and 74,768-byte map.
There is **no proof-work or BPF-slot improvement**; JIT code falls two bytes.
[Measurements](measurements.csv), [accesses](record-accesses.csv),
[emitted stores](emitted-spill-stores.csv), [stack](stack.csv).

All **1,004 original native calls / 2,008 compiled comparisons pass**, zero
errors. Both forms preserve 192,440 ordered byte reads and all 192,712
pending/completed records, independently modeled across 128 backing words
and two controls. Every corresponding record also matches the other form.
Each returns pending 95,352 times, maximum 2,049, including the same 120
final zero-count pending states. No source check, count or read is removed.

Native exit histories plus the emitted three/two store paths imply
**288,107 -> 96,356** word-15 writes per form over this fixture set.
These are derived counts, not an instrumented hardware store count or a
runtime-cycle measurement. The extra register setup in the new pending path
helps explain why fewer store sites do not yield fewer BPF slots; no separate
cost attribution is measured.

The placement rule orders stores before phase/result publication **in LLVM
IR**. LLVM can reorder these ordinary independent stores before return:
the emitted pending path writes phase 1 before word 15. This preserves this
experiment's contract because the record is exclusive and observed only
after return; it does not implement concurrent phase-flag publication.

## What it teaches

A return-PHI spill needs its final selected value when a step returns.
It need not expose intermediate predecessor assignments inside an exclusively
owned entry. Definite assignment at every active boundary lets the compiler
sink these stores without loading an old value or adding a dirty-state
branch. The unchanged returned-record model is a stronger check than result
pointers alone. Source buffers, pointer typing/lifetime, live alias/effect
inference and compiled runtime resumption remain separate obligations.

Reproduce:

```sh
python3 experiments/proto/archive/loops/strnchr-return-spill-stores/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/strnchr-return-spill-stores/extract.py --raw results/<fresh-run>
```

[Short analysis](analysis.md), [measurements](measurements.csv),
[record audit](record-audit.csv), [cases](cases.csv), [native results](native.csv),
[store counts](store-counts.csv) and [attempts](attempts.csv) accompany
compressed raw `results/proto-strnchr-return-stores-20261014-preflight/`
and `-01/`. No canonical IR, BTF or image is copied. Temporary selected
workspaces are removed, and no workstream `.build` tree is created.
