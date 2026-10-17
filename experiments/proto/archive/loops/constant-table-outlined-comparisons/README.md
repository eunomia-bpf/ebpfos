# Separate literal comparisons after recovering source bounds

## Question

For `lookup_constant` at known immutable table arguments, does keeping each
bounded string comparison in a separately verified function reduce proof
work? Does returning only the equality predicate improve that choice?

WK STATUS's BusyBox blockers and next layer were checked first, followed by
the BusyBox loop/complexity worklist and existing prototype READMEs. WK
`184705Z` records this function as `loop_bound` on 842 overlapping BusyBox
paths. U's [later check](../../../../u-imports/busybox-loop-group-20261014/analysis.md)
admits its caller body but still rejects its real `strcmp`. The previous
[literal-bound prototype](../constant-table-source-peeling/README.md) already
measured peeling and generic cuts. Those are controls here; the new question
is the comparison's verification boundary and returned information. Neither
experiment establishes a new admission for the generic original.

## Setup

The complete canonical Linux `lookup_constant` and `strcmp` bodies and their
actual immutable Boolean/mount-option tables supply the input. The small
selected extraction is reused compressed; the default runner extracts these
two bodies and eighteen globals directly from canonical IR in place. LLVM
data layout gives 16-byte rows, name pointer at 0 and i32 value at 8.

| Table | Non-NULL rows | Comparison bounds, including literal NUL |
| --- | ---: | --- |
| `bool_names` | 6 | 2, 2, 6, 3, 5, 4 bytes |
| `common_set_sb_flag` | 5 | 8, 9, 5, 3, 5 bytes |
| `common_clear_sb_flag` | 4 | 6, 11, 7, 3 bytes |

Each bound comes from an initialized immutable literal's actual terminating
byte. At that byte, a nonzero query mismatches and a zero query completes.
The query can be longer; no query cap or progress promise is added.

C++ transforms LLVM IR and calls libbpf's C API. Python builds, orchestrates
and reports. Separate four-vCPU KVM boots execute the original Linux bodies
and the BPF forms. Native uses the real source globals and actual `strcmp`;
an observed clone matches its answer and records memory reads. Compiled
forms use checked private query storage. The generic control reads a private
equivalent of the tables; specialized code folds source constants. Native
literal offsets follow the selected table field, allowing merged literals.

The reused image is Linux 7.1.8 #6, LLVM/LLD 18.1.3, SHA-256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
It includes the already approved generic checker extensions. Verifier/JIT
analyses and budgets are unchanged. It differs from historical full WK and
latest scoped WK images. These are private source executions, not live
kernel lookup objects or a BusyBox run.

## Exact transformation for U

1. Specialize the complete caller only when its table argument is the exact
   immutable global. Derive row layout, sentinel and referenced literal
   bounds from LLVM initializers. Names select the experiment inputs, not
   the transformation's eligibility. Keep query and fallback dynamic.
2. Keep the real `strcmp` calls while peeling the table loop by `rows + 1`
   visits: 7/6/5. LLVM LoopSimplify and loop-closed SSA prepare the loop.
   Ordinary peeling retains its residual and original exits; propagation of
   the actual NULL-name sentinel makes the residual unreachable. Preserve
   call order, first-match branches and fallback.
3. **Plain outlined form, variant 3:** for each surviving actual comparison
   call, clone the complete `strcmp` body into
   `constant_compare_N(i64 query_address) -> i32`. Map its query pointer from
   that scalar argument and its name pointer to that call's actual literal.
   Peel the comparison by that literal's own extent, with loop-closed SSA.
   Constant NULs eliminate the residual; ordinary immutable byte loads fold.
   Retain every query read and its order. The diagnostic checked reader is
   inserted at the source query load before cloning; it does not implement
   comparison. The helper returns the original signed comparison bits.
4. **Equality form, variant 4:** require that the original call has exactly
   one use, an equality/inequality comparison with zero. Change each helper
   return `r` to the i32 zero-extension of `r == 0`, then simplify ordinary
   IR. Replace the caller's `strcmp(...) == 0` with `helper(...) != 0`, or
   invert correspondingly for `!= 0`. Refuse other result uses. Only unused
   ordering calculations disappear; no source read or branch-to-next-row
   decision is omitted. Both forms keep an ordinary i32 return prototype.
5. Give each helper external linkage, default ELF visibility, `noinline`,
   and matching BTF: one scalar i64 argument, i32 result. Restore these
   properties after cloning. Actual verifier logs must independently check
   the helper, caller and checked reader. Each source comparison is one
   complete returning call; it owns no saved continuation.
6. Preserve the caller's selected-value join. Fold its final i32 load through
   constant row-pointer PHIs into an i32 PHI carrying each predecessor's own
   initialized value. Refuse unsupported/mutable/volatile/atomic/cyclic or
   undefined cases. Preserve selected and fallback i32 bits.

The inlined control, variant 2, uses the earlier table-maximum comparison
peel counts 6/9/11. The outlined recipe uses each literal's own bound. Both
use the same source facts and have identical query histories; their total
cost difference describes these complete recipes. Variants 3 and 4 use the
same per-literal bounds and call boundaries, isolating result projection.
[outlining.csv](outlining.csv) maps all helper instances to their source
literal, bound, signature and named check.

**Cuts, saved state and resumption:** variants 2/3/4 have no loop cuts, cursor
spills, pending returns or active resume phase. Both loops have disappeared.
Query cursors and comparison temporaries live only within returning calls.
The common six-word/48-byte diagnostic record is:

| Word | Meaning |
| --- | --- |
| 0 | Unused table argument; the specialization fixes its source global |
| 1 | Private query address |
| 2 | Fallback's low i32 bits |
| 3 | Unused |
| 4 | Phase 0 initial, 3 complete |
| 5 | Zero-extended i32 result bits; sentinel before completion |

Phase 0 executes the entire lookup, publishes word 5 and phase 3, and returns
complete (1). Phase 3 re-entry is unchanged complete; other phases/NULL record
return invalid (2). There is no suspended source work to resume.

**Generic two-cut control, variant 1:** its 29-word/232-byte record remains
unchanged. Phase 1 cuts `lookup_constant.bb.2 -> bb.1` after advancing the
row and reading a non-NULL next name. Save next row/name in words 15/16,
copy 15→19 and 16→18, retain fallback in 24, then publish phase/pending (0).
Resume at the next row through 18/19, resetting query from captured word 7.
Phase 2 cuts `linux_constant_strcmp.bb.3.i -> bb.1.i` after equal nonzero
bytes and both pointer increments. Save advanced name/query in 13/14,
copy 14→20 and 13→21, and set comparison-result word 22 to zero before
pending. Resume the next pair through 20/21, retaining the current row.
Words 6–8 capture arguments; 9 is the initial name; 10/11 byte samples;
12 unequal result; 17 matched value; 23 selected row; 25–28 header reloads.
PHI stores precede pending. Source NULL/mismatch/NUL exits remain intact.
[saved-state.csv](saved-state.csv) and [boundaries.csv](boundaries.csv) give
every definition and assignment. This control adds no total completion cap.

## Result

All listed transformed forms pass. Work is the whole loaded program's
processed-instruction count, including checked functions, not caller-only
work. The work limit remains 1,000,000.

| Table/form | Verifier work | BPF slots | JIT bytes |
| --- | ---: | ---: | ---: |
| Boolean, inline | 424 | 242 | 1,202 |
| Boolean, outlined ordering | 498 | 348 | 1,660 |
| Boolean, outlined equality | 421 | 284 | 1,464 |
| Set flags, inline | 474 | 298 | 1,487 |
| Set flags, outlined ordering | 591 | 408 | 1,931 |
| Set flags, outlined equality | 479 | 333 | 1,706 |
| Clear flags, inline | 440 | 277 | 1,390 |
| Clear flags, outlined ordering | 538 | 371 | 1,765 |
| Clear flags, outlined equality | 439 | 305 | 1,567 |

The generic uncut control rejects at 8,193 jumps after 73,747 processed
instructions. Its two-cut control passes at 301 work, 204 slots and 1,097
JIT bytes. Its 15,140 pending records are controls, not a new cut result.
All specialized records are 48 bytes with zero pending returns. Fixed backing
map size remains 15,392 bytes. No workload timing comparison is made.

All **2,184 original cases / 8,736 compiled comparisons match**, zero errors.
The independent report reconstructs all 47,168 generic reads, each form's
17,324 specialized query reads, every 8,192-byte final input, and all 128
captured words at every control pending boundary. Specialized traces equal
the original query-read subsequence; folded table/name reads are explicitly
absent. Done/invalid re-entry and pending sentinels pass. Cases include
all source names, prefixes, changed bytes, NUL/high-byte positions, 60 embedded
NUL suffixes, 72 queries at least 1,023 bytes long, lengths through 2,047,
and four signed fallback patterns. All helpers receive named global checks.

## What it teaches

Separating comparisons shrinks the caller from 172/228/207 slots to
42/38/34, but increases total work and code. Returning only information
used by the caller saves 77/112/99 work and 64/75/66 slots relative to
outlined ordering. Its total proof work is close to inline, while total
code remains larger. These small tables do not justify automatic outlining;
U can use the explicit result-use requirement and measure both whole-program
cost and the size of each verification unit.

Live query authority, lifetime, fault equivalence and runtime integration
remain open. The generic original and unknown/mutable tables still need
their own proof or cuts. Original WK admission and BusyBox closure gains are
zero. No product edit, native entry, KOperation, checker/budget change or
whole-image batch is included.

[Analysis](analysis.md), [measurements](measurements.csv), [deltas](deltas.csv),
[function sizes](function-code.csv), [cases](cases.csv), [coverage](coverage.csv).
Raw is compressed under `results/proto-constant-table-outline-20261014-preflight/`,
`-01/` and `-02/`; canonical IR/BTF/images are never copied.

```sh
python3 experiments/proto/archive/loops/constant-table-outlined-comparisons/run.py --out results/<fresh>
python3 experiments/proto/archive/loops/constant-table-outlined-comparisons/extract.py --raw results/<fresh>
# Re-audit the publication's unchanged controls and first outlining pair:
python3 experiments/proto/archive/loops/constant-table-outlined-comparisons/extract.py --raw results/proto-constant-table-outline-20261014-02 --before results/proto-constant-table-peeling-20261014-02 --plain-raw results/proto-constant-table-outline-20261014-01
```
