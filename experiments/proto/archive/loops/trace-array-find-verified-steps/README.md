# Returning steps for Linux trace-array lookup

**Question.** Can the existing generic loop cut admit `trace_array_find`
with its actual `strcmp` closure, preserving list traversal, comparison
restart and the first matching object without changing verifier limits?

**Setup.** One recursive extraction from WK's prepared `163930Z` LLVM module.
C++ inlines the real Linux comparison and applies the parser prototype's
backedge cut unchanged. Separate native and eBPF KVM guests test 888 private
circular lists with 0–257 original-sized objects and query names through 4,095 bytes.
Cases include NULL names, duplicate matches, long common prefixes, unsigned
bytes, and mismatches that advance to another object. Native runs the original
and an observation clone; an independent equality scan checks the answer.

**Result.** Unsplit rejects with `infinite loop detected at insn 46` after
170 processed instructions. Step and sixteen-call group verify independently
with the 1,000,000-instruction limit unchanged. All **1,776 comparisons**
preserve the first matching object or NULL, **2,255,238 ordered reads** and
unchanged input objects, zero errors.

| Calls per entry | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 177 / 937 | 244 / 19 | 538,422 |
| 16 | 240 / 1,222 | 304 / 26 | 33,264 |

Both source backedges execute in the single-step form: 30,459 list advances
and 507,963 byte-comparison continuations. Every pending read prefix matches
native, and the result sentinel stays unchanged. Completed re-entry is
idempotent; invalid control positions refuse without changes. The record
is 192 bytes; no carried-state encoding is refined.

**What it teaches.** The same generic cut preserves a nested source helper
and the surrounding list search. It must keep the current object while a
comparison is pending, restart both byte cursors for the next object, skip
NULL names, and stop at the first duplicate. A finite call group supplies
no list or string completion bound. Diagnostic nofault reads isolate control
flow; live typed objects, locking, lifetime and compiled re-entry remain open.

[Analysis](analysis.md), [measurements](measurements.csv), [comparisons](cases.csv),
[native controls](native.csv), [attempts](attempts.csv). Compressed raw:
`results/proto-trace-array-find-verified-steps-20261012-01/` and `-02/`.
The first native run matches every answer but nine traces exceed the fixture's
16,384-event buffer. Enlarging diagnostic storage to 32,768 events and the
controller timeout guard allows the second run to retain complete evidence.
Both guests pass on that retry; the first failure remains recorded.

Compilation: LLVM 18.1.3/BPF v3. Existing image SHA256:
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`,
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0/binutils 2.42.
Each guest has four vCPUs and 1 GiB RAM. This is not pristine upstream Linux
or WK's current L1 image. No timing claim is made.

The [current native-set plan](../../../../../docs/native-set.md) is followed;
its completed matching-image WK admission effect remains pending at selection.
This compiles system logic and builds no KOperation or native registration.
No product changes, whole-image batch or WK gain. Canonical IR, BTF and the
image are read in place. LLVM changes and libbpf control are C++; Python only
orchestrates and reports.

```sh
python3 experiments/proto/archive/loops/trace-array-find-verified-steps/run.py \
  --out results/<fresh-run> --source <existing-prepared-module>
python3 experiments/proto/archive/loops/trace-array-find-verified-steps/extract.py \
  --raw results/<fresh-run>
```

The publication extract uses `--raw results/proto-trace-array-find-verified-steps-20261012-02`
and `--prior results/proto-trace-array-find-verified-steps-20261012-01` to retain
the actual failed attempt. If WK retires the prepared module, decompress the
small retained `source.bc.gz` and pass `--selected <derived-unit-path>`.
Expanded work is removed after compressed sources, objects and guest evidence
are retained.

Next distinct candidate: `perf_event_groups_first`'s tuple comparison and
leftmost matching tree entry, subject to re-ranking against WK's completed
native-set failures. The native-only latched-tree/NMI question is already
measured and is not repeated here.

## Compiler shape for U

The [exact shared cut, state and resumption description](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u) applies to this prototype's returning forms. Each taken source backedge stores its own header phase after predecessor values and source effects have been saved, then returns pending. Re-entry dispatches to that header; it does not restart the function or replay earlier source writes. The record size, source loops and measured effects above belong to this experiment; its private memory adapters do not establish live pointer or writer authority.
