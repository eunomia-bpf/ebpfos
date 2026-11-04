# Source literal tables can remove both lookup loops

## Question

Can specializing `lookup_constant` for an actual immutable caller table,
then peeling its source loops, avoid the saved cursors required by returning
steps? The comparison remains the actual Linux `strcmp`, not a replacement.

Current WK STATUS blockers/next layer, existing prototype READMEs and U's
reports were checked first. WK `184705Z` lists `lookup_constant` as
`loop_bound` on **842 overlapping BusyBox paths**. U's later
[check](../../../../u-imports/busybox-loop-group-20261014/analysis.md) already admits
its caller body but still stops in the real `strcmp`. The earlier
[constant lookup prototype](../constant-lookup-verified-steps/README.md)
already measured cutting both loops; that is this experiment's control.
The new question is source-derived bounds at **known literal-table calls**.
There is no new generic-original admission or BusyBox closure credit.

## Setup and source bounds

C++ reads the canonical LLVM initializers for three real caller tables:

| Source table | Non-NULL rows | Maximum name reads | Longest name including NUL |
| --- | ---: | ---: | ---: |
| `bool_names` | 6 | 7 | 6 bytes |
| `common_set_sb_flag` | 5 | 6 | 9 bytes |
| `common_clear_sb_flag` | 4 | 5 | 11 bytes |

These are the Boolean-parameter and common mount-flag tables used by Linux.
The selected input contains `lookup_constant`, `strcmp`, three immutable
tables and their fifteen immutable literal globals. Row layout comes from
LLVM's data layout: 16 bytes, name pointer at 0 and i32 value at 8. The
compiler requires initialized constant storage, an actual NULL-name sentinel
and an actual NUL in each referenced literal allocation. It reads source
bytes and pointer offsets; it does not match table contents by spelling.
[tables.csv](tables.csv) and [table-entries.csv](table-entries.csv) retain
every source row, value and string bound.

A comparison stops at a mismatch or equal NUL bytes. When the literal's NUL
is reached, a nonzero query byte mismatches; a zero query byte completes the
match. Thus the literal bounds that comparison even when the query is much
longer. No query-length cap or source progress promise is introduced.

Separate four-vCPU KVM guests run the original Linux body and compiled forms.
Native uses the actual immutable globals, actual `strcmp` and private queries.
An observed clone agrees with the original and records table/name/query reads.
Native literal addresses are normalized by the selected table field and byte
offset, allowing the linker to share literal storage. Generic compiled steps
read an equivalent private image. Specialized compiled code uses the source
constants; its unused fixture table copy supplies no proof or immutability.

The reused WK `093522Z` image is Linux 7.1.8 #6, LLVM/LLD 18.1.3, SHA-256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
It includes the already approved generic checker extensions. Verifier/JIT
analyses and limits remain unchanged. It differs from historical full WK
and latest scoped WK images. No live kernel table or BusyBox closure executes.

## Exact transformation for U

For a call whose table argument is the **exact immutable global**:

1. Clone the complete source caller for that constant argument. Keep query
   and i32 fallback as ordinary dynamic arguments. Do not use this clone for
   an arbitrary runtime table. Table names select this prototype's inputs;
   constant initializers and layouts establish the transformation facts.
2. Keep the original comparison call while peeling the table loop. Prepare
   the selected loop with LLVM LoopSimplify and loop-closed SSA. Peel
   `rows + 1` visits: 7/6/5 here. Ordinary peeling retains a residual loop
   and every original exit; it adds no early return at that count. Constant
   propagation of the source sentinel makes the extra visit and residual
   loop unreachable. At most 6/5/4 comparison calls survive.
3. Inline those actual `strcmp` calls. Before duplication, this diagnostic
   binds only the query-byte read to the checked reader, preserving its
   ordered history; immutable table/literal reads remain foldable LLVM loads.
   Peeling each comparison by that table's maximum literal extent, 6/9/11,
   likewise retains a residual until constant NULs prove it unreachable.
   Run LoopSimplify/loop-closed SSA again after cleanup before each new peel.
4. Keep the first-match return join. Its remaining i32 load can address a
   PHI of constant row pointers. Fold it by forming an i32 PHI with the
   corresponding source constant value on **each original predecessor**.
   Constant GEP offsets are accumulated and checked against the initialized
   immutable allocation. Cycles, unsupported pointers, mutable storage,
   volatile/atomic loads and undefined/poisoned values are not folded.
   Picking a single row's value would change results.
5. All source loops and literal-memory loads are now gone. The generated
   code retains the source query comparisons, first-match branches and i32
   fallback/result bits. The verifier sees an ordinary acyclic function.
   No counter, artificial exit, hidden loop or new primitive is introduced.

**There is no loop cut in the specialized form.** Query cursors and branch
values live within one invocation, in ordinary compiler temporaries. It
never returns pending and has no active resume phase. The shared diagnostic
record has six eight-byte words / **48 bytes**:

| Word | Meaning |
| --- | --- |
| 0 | Unused table argument in the common fixture; the clone's table is fixed |
| 1 | Query address in the checked private fixture |
| 2 | Fallback's low i32 bits |
| 3 | Unused |
| 4 | Phase 0 initial or 3 complete |
| 5 | Result bits; sentinel before completion |

Initial entry executes the whole lookup, stores the zero-extended i32 result
in word 5, writes phase 3 and returns complete (1). Phase 3 re-entry returns
unchanged complete. Other phases return unchanged invalid (2). There is no
source work to resume. This record is the common reporting interface, not a
claim that all six words are necessary for a direct specialized call.

The **generic two-cut control** keeps its original 29-word / 232-byte record:

| Phase | Exact cut and saved copies | Resume |
| --- | --- | --- |
| 1 | `lookup_constant.bb.2 -> bb.1`, after advancing the row and reading a non-NULL next name; save next row in 15, name in 16, copy 16→18 and 15→19, retain fallback in 24, then phase/pending | Enter the next row with words 18/19; reset query cursor from captured word 7 and name cursor from word 18 |
| 2 | `linux_constant_strcmp.bb.3.i -> bb.1.i`, after equal nonzero bytes and both increments; save advanced name/query pointers in 13/14, copy 14→20, 13→21, write comparison result 0 to 22, then phase/pending | Read the next byte pair through saved 20/21; retain the selected row and do not restart its prefix |

Its words 6–8 capture arguments; 9 is the initial name; 10/11 are byte samples;
12 is the last unequal-byte result; 13/14 advanced name/query cursors; 15/16
next row/name; 17 matched value; 18/19 row PHIs; 20/21 comparison PHIs; 22
comparison-result PHI; 23 selected row; 24 return-value PHI; 25 row-header
reload; 26/27 name/query reloads; 28 selected-row reload. Words 0–5 have the
common argument/phase/result arrangement. PHI stores precede pending status 0.
NULL next names and completed comparisons keep their source exits. Completion
uses phase 3; done/invalid entries are unchanged. No total retry or string cap
is added. [saved-state.csv](saved-state.csv) and
[boundaries.csv](boundaries.csv) map every definition and assignment.

## Measured result

| Form | Verifier work | Record | BPF slots | JIT bytes | Pending returns |
| --- | ---: | ---: | ---: | ---: | ---: |
| Generic uncut | Rejects: 8,193 jumps; 73,747 work | — | — | — | — |
| Generic two cuts | 301 | 232 B | 204 | 1,097 | 15,140 |
| Boolean-table specialization | 424 | 48 B | 242 | 1,202 | 0 |
| Set-flag specialization | 474 | 48 B | 298 | 1,487 | 0 |
| Clear-flag specialization | 440 | 48 B | 277 | 1,390 | 0 |

The 1,000,000-instruction limit is unchanged. All four final step functions
and their reader receive named independent global successes. The fixed
15,392-byte diagnostic map is unchanged; record savings do not shrink it.
There is no runtime timing or speed ranking.

All **2,184 original cases / 4,368 compiled comparisons match**, zero errors.
The report independently checks all 47,168 control reads, all 17,324 specialized
query reads, full 8,192-byte inputs, and **every captured 128-word record at
15,140 control pending boundaries**. The specialized histories exactly equal
the original query-read subsequences. Eliminated table/name reads are from
immutable source storage; they are not claimed to remain in the specialized
history. Done and invalid re-entry pass.

Cases include all source names, prefixes, changed/NUL/high-byte positions,
60 explicit NUL-suffix queries, 72 queries at least 1,023 bytes long, and four i32
fallbacks. There are 240 found and 1,944 absent cases, with 972 negative-result
bit patterns. Queries reach 2,047 bytes, while the greatest source query
offset is ten. Only the source literal's terminating byte bounds comparison.

The first successful pair inherited hidden source visibility, so its step was
checked in caller context. The final pair restores default visibility for the
new adapter and receives named independent checks with its actual record
prototype. BPF `.text` and entry bytes remain identical across all five
objects. Their on-disk BTF FUNC linkage was already global in both pairs;
ELF visibility and the actual verifier logs distinguish these checks.
[Code comparison](code-comparison.csv) retains that distinction.

## What it teaches

A known immutable key can bound a comparison without bounding the query.
Combining that fact with a real table sentinel removes both loops at those
call sites. This saves 184 bytes of record and all pending returns here,
while duplicating code and increasing verifier work. The generic exported
lookup and mutable/unknown tables still need their own proof or loop cuts.
Specializations should be selected using their code/proof costs and real
constant arguments, not installed as a replacement for every table call.

This fixture supplies no live query pointer authority, object lifetime,
fault equivalence or compiled-runtime integration. Original WK admission and
BusyBox closure gain are zero. No product edit, native entry, KOperation,
checker change, budget change or whole-image run is included.

[Analysis](analysis.md), [measurements](measurements.csv), [coverage](coverage.csv),
[native cases](native.csv), [compiled cases](cases.csv), [attempts](attempts.csv).
Five preparation attempts and two KVM pairs are compressed under
`results/proto-constant-table-peeling-20261014-preflight/`, `-preflight-02/`
through `-preflight-05/`, and `-01/`/`-02/`. Canonical IR/BTF/images are reused
in place. Python orchestrates/reports; C++ transforms IR and controls libbpf.

```sh
python3 experiments/proto/archive/loops/constant-table-source-peeling/run.py --out results/<fresh>
python3 experiments/proto/archive/loops/constant-table-source-peeling/extract.py --raw results/<fresh>
# Re-audit this publication and its visibility comparison:
python3 experiments/proto/archive/loops/constant-table-source-peeling/extract.py --raw results/proto-constant-table-peeling-20261014-02 --before results/proto-constant-table-peeling-20261014-01
```

`--source <selected.bc.gz>` reuses the small complete selected extraction.
With no source option, C++ discovers the actual constant dependencies and
`llvm-extract` selects only these two bodies and eighteen globals.
