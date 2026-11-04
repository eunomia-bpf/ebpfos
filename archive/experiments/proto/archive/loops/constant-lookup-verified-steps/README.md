# Preserve the selected constant through two loop cuts

## Question

Can the unchanged loop cut admit `lookup_constant` while preserving the NULL
name sentinel, the first exact match, and the signed selected value or fallback?
The uprobe prototype listed this next target. Completed WK `163930Z` records
it as a loop-bound blocker on **11 overlapping BusyBox paths**;
[priority.csv](priority.csv) retains that selection. Native-aware admission
and re-ranking are still pending.

Earlier prototypes measured string comparison and list lookup returning an
object. This question checks a terminated table returning an integer: an empty
string is a valid key, a NULL name ends the table, and a negative selected value
must remain distinct from the fallback. No earlier constant-table measurement
was found in the prototype READMEs.

## Setup

One recursive extraction reads canonical LLVM 18.1.3 IR in place. The source
contains the table loop and calls the actual Linux `strcmp`. C++ inlines that
helper and reuses the [unchanged generic cut](../integer-parser-verified-steps/shape.cpp).
There are two nested loops. No bound is invented, encoding refined, machine
operation added, or native-set entry registered.

Separate four-vCPU, 1-GiB KVM guests run 1,172 plans. Native runs the original
body and an observation clone; an independent first-key selection checks the
answer. Compiled readers observe the same private memory. Plans include the
Linux boolean table with every sentinel position, empty keys, duplicate keys,
embedded NULs, bytes 1–255, signed values/fallbacks, 128-entry tables and common
prefixes through 2,047 bytes. Allocations include terminators and diagnostic
traces. Table rows have the actual 16-byte layout: name at 0, value at 8.
LLVM shares this structural type with `pt_regs_offset` in the canonical IR.

## Result

| Form | Admission / processed instructions | Comparisons | Pending returns |
|---|---|---:|---:|
| Uncut | 8,193-jump limit; 73,747 processed | unrun | unrun |
| One step per entry | admitted; 296 processed | 1,172 | 75,585 |
| Sixteen steps per entry | admitted; 359 processed | 1,172 | 4,413 |

Both steps and the group have complete named global checks with the
1,000,000-instruction limit unchanged. They use 213/276 BPF slots and
1,141/1,426 JIT bytes. All **2,344 comparisons and 318,718 ordered reads**
match separate native execution, zero errors. All **1,172 original calls**
and their observation clones match independent first-key selection.

There are 469 found and 703 absent results; 823 return negative i32 bit patterns.
Native reads independently recover 3,735 table advances and 71,850 byte
continuations, matching every single-step phase count. All 79,998 pending
prefixes preserve the result sentinel and ordered trace. Maximum pending
returns are 8,240 versus 515 per request, without truncating work. Done and
invalid-phase re-entry preserve the entire record and input image.

Actual existing image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42; SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM/BPF target: 18.1.3, `v3`. This dirty image differs from pristine upstream
and WK's current L1 image; verifier/JIT and budgets remain unchanged.

[Measurements](measurements.csv), [comparisons](cases.csv),
[native controls](native.csv), [coverage](coverage.csv),
[native edges](native-edges.csv), [boundaries](boundaries.csv).

## Exact compiler shape for U

Cut only these two taken source backedges, after predecessor stores:

- After a mismatch, original block `10` increments the table pointer and reads
  the next name. Its non-NULL edge to `.preheader` (`lookup_constant.bb.1`)
  selects phase 1. The NULL edge completes with the fallback without pending.
- Linux `strcmp` block `12` advances both byte pointers. Its equal, nonzero
  edge to block `3` (`linux_constant_strcmp.bb.1.i`) selects phase 2. An unequal
  pair ends this comparison; an equal NUL pair selects the current row's value.

The table loop has depth 1 and the comparison depth 2. Phase 1 restarts the
query byte cursor for the already selected next row/name. Phase 2 retains both
advanced byte cursors and the current table row; it must not restart the table
or comparison. The row value is read only after a complete exact match.

The unchanged record has 29 cells/232 bytes. Cells 0–2 supply table pointer,
query pointer and the fallback's low 32 bits; cell 3 is unused; 4 is the phase;
5 is the result; 23 cells hold demoted cross-block integers, pointers and PHIs.
These retain captured arguments, the current row/name, both comparison
cursors, byte/exit values and selected return value. They use the existing
full-width cells. The source i32 result is zero-extended as its raw bits;
negative integers are not converted to a different signed value.

Phase 0 captures the request and enters the source. Resumption dispatches to
the saved header without replaying prior reads. Completion stores the result,
sets phase 3 and returns 1. Pending returns 0 with the result sentinel intact;
already done returns 1; NULL/invalid phase returns 2. Sixteen finite ordinary
calls share an entry; they impose no table or string completion bound. See the
[shared demotion rule](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u).

## What it teaches

A NULL table name and an empty string have different meanings. The cut must
preserve the current row through its nested comparison, restart only the byte
cursors when advancing rows, and return the first matching row's integer even
when another duplicate has a different value. Completion must preserve the
source's i32 bits for both selected values and fallback.

This private reader contract does not establish live Linux table/name lifetime,
caller authority or compiled runtime entry. No product change, whole-image
admission gain or timing is claimed. Next distinct BusyBox candidate:
`rb_next_postorder`, subject to WK re-ranking and existing measurements.

[Analysis](analysis.md), [attempts](attempts.csv). Compressed raw:
`results/proto-constant-lookup-20261012-preflight/`, `-01/` through `-03/`.
The first attempt retains a controller compilation failure before any guest;
`-02` contains execution, `-03` exact-object named loads only.

```sh
python3 experiments/proto/archive/loops/constant-lookup-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/constant-lookup-verified-steps/retry.py --raw results/<fresh-run> --out results/<fresh-named-run>
python3 experiments/proto/archive/loops/constant-lookup-verified-steps/extract.py --raw results/<fresh-run> --retry results/<fresh-named-run>
```

The runner reuses the compressed single-function preflight extraction; `--source`
accepts that selected bitcode in gzip form. Canonical IR, BTF and images are
never copied. Python orchestrates/reports; C++ transforms LLVM and controls libbpf.
