# Preserve the first differing argument through two loop cuts

## Question

Can the unchanged loop cut admit `trace_probe_compare_arg_type`, retaining the
first differing argument and the source's type/count/name comparison order?
The ACPI argument prototype listed this next. Completed WK `163930Z` records
a jump-limit blocker on **841 overlapping BusyBox paths**;
[priority.csv](priority.csv) retains the selection. Native-aware admission and
re-ranking remain pending. Existing prototype READMEs contain no measured
paired argument-array comparison. Earlier string/table experiments do not
answer its length-first exit and short-circuit field selection.

## Setup

One recursive extraction reads canonical LLVM 18.1.3 IR in place. C++ inlines
the actual Linux `strcmp`, then uses the
[unchanged cut](../integer-parser-verified-steps/shape.cpp). The array loop is
outermost; string comparison is nested. Neither encoding nor bounds change.
There is no new KOperation, registration, product rule or whole-image batch.

Separate four-vCPU, 1-GiB KVM guests run original native code and compiled
forms. An observation clone records reads and matches the original. An
independent model chooses the first pair with differing metadata or visible
name; unequal array lengths return the smaller count plus one immediately.
The compiled readers use the same private bytes and normalized addresses.

The 1,158 plans include equal arrays of 0–128 arguments; first/middle/last
mismatches and later decoys; differing type identities, element counts and
names; simultaneous differences; empty and embedded-NUL strings; every byte
1–255; names through 2,047 bytes; shared objects/names; and NULL type identities.
Names at a type/count mismatch are deliberately NULL: the source must exit
before reading them. Forty-two unequal-length plans include `UINT_MAX-1` and
`UINT_MAX` without walking large arrays. Equal oversized arrays are untested.
Source probe header: 48 bytes, count at 32, flexible arguments at 48.
Argument: 56 bytes, element count at 16, name at 24, type identity at 48.

## Result

| Form | Admission / processed instructions | Comparisons | Pending returns |
|---|---|---:|---:|
| Uncut | 8,193-jump limit; 196,619 processed | unrun | unrun |
| One step per entry | admitted; 388 processed | 1,158 | 147,094 |
| Sixteen steps per entry | admitted; 451 processed | 1,158 | 8,928 |

The step and group have complete named global checks, with the
1,000,000-instruction limit unchanged. They use 281/344 BPF slots and
1,437/1,722 JIT bytes; the diagnostic map is 823,328 bytes, mostly read traces.
All **2,316 comparisons and 755,112 ordered reads** match separate native
execution, zero errors. All **1,158 original calls** and observation clones
match the independent model, and source bytes stay unchanged.

There are 467 equal results and 691 differing results. All 42 unequal-length
cases read only the two counts; two return i32 patterns with the high bit set.
Native traces independently recover **12,278 array backedges** and
**134,816 string backedges**, matching every single-step phase count. Type
mismatches skip element counts and names; count mismatches skip names. Shared
name pointers still retain the source's two ordered byte reads.

All 156,022 pending prefixes preserve the result sentinel and read order.
Maximum pending returns are 6,143 versus 383; completion is never truncated.
Done and invalid-phase re-entry preserve the entire record and input image.
No failed build, guest or extract; the uncut refusal remains retained.

Actual existing image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42; SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM 18.1.3, BPF `v3`. This dirty image differs from pristine upstream and WK's
current L1 image; verifier/JIT and budgets are unchanged.

## Exact compiler shape for U

Cut only these taken source backedges, after predecessor stores:

- After an equal name, original block `38` (`trace_probe_compare_arg_type.bb.9`)
  increments the i32 index. Its not-at-count edge to `.preheader`
  (`trace_probe_compare_arg_type.bb.5`) selects phase 1. At count, return zero.
- Linux `strcmp` block `12` (`linux_trace_strcmp.bb.3.i`) advances both byte
  pointers. Its equal, nonzero edge to block `3` (`linux_trace_strcmp.bb.1.i`)
  selects phase 2. An unequal byte pair completes with current index plus one;
  an equal NUL pair finishes this name and continues the array loop.

Phase 1 resumes the next pair using the incremented index and captured roots
and count. Phase 2 retains the current pair/index and both advanced byte
cursors; it must not repeat the type, element-count or name-pointer reads.
Length comparison is a prefix and never repeats on resumption. Type identity
is compared without dereferencing the type object. Earlier field mismatches
complete before any later field access.

The unchanged record has **31 cells/248 bytes**. Cells 0/1 supply the two roots;
2/3 are unused; 4 is phase; 5 is result. Twenty-five full-width cells hold
demoted cross-block integers, pointers, PHIs and exit values: captured counts,
array index, pair/name addresses, byte cursors and selected return value.
Original widths and signed index extension stay intact. The source i32 result
is zero-extended as its raw bits, including the unequal-count high-bit cases.
No carried-state representation is refined.

Phase 0 captures the request. Resumption dispatches to a saved header.
Completion stores the answer, sets phase 3 and returns 1. Pending returns 0;
already done returns 1; NULL/invalid phase returns 2. Sixteen finite ordinary
calls share an entry; this supplies no source completion bound.

## What it teaches

A nested comparison must retain the enclosing pair and its first-difference
index. Finishing a string comparison advances the array only after equal NUL;
resuming a string comparison cannot restart the metadata checks. Equal type
identities do not require dereferencing type objects, and a later NULL name
is safe only because the earlier source field causes the exit.

Private immutable bytes do not establish live probe/name lifetime, locking,
field/caller authority or compiled runtime entry. No whole-image admission
gain, BusyBox execution or timing is claimed. Next distinct scheduler candidate:
`pick_earliest_pushable_dl_task`, subject to WK re-ranking and existing results.

[Analysis](analysis.md), [measurements](measurements.csv), [cases](cases.csv),
[native](native.csv), [coverage](coverage.csv), [native edges](native-edges.csv),
[boundaries](boundaries.csv), [priority](priority.csv).
Compressed raw: `results/proto-trace-arg-20261013-preflight/` and `-01/`.

```sh
python3 experiments/proto/archive/loops/trace-argument-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/trace-argument-verified-steps/extract.py --raw results/<fresh-run>
```

The runner reuses the compressed selected extraction; `--source` accepts its
gzip bitcode. Canonical IR/BTF/images are never copied. Python orchestrates and
reports; C++ transforms LLVM and controls libbpf. Expanded work is removed;
compressed evidence remains untracked.
