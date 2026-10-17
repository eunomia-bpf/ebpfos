# Property-array lookup with a saved name comparison

**Question.** Can the unchanged loop split admit canonical `property_entry_get`,
retaining its NULL-table exit, NULL-name sentinel and first matching property?
Completed WK `084455Z` records its loop rejection on **838 overlapping BusyBox
paths**. The larger blockers and prior next-layer targets are already measured;
no earlier README measures this root.

**Setup.** One recursive extraction reads canonical LLVM 18.1.3 IR in place.
C++ inlines the actual Linux `strcmp`, then applies the existing
[generic split](../integer-parser-verified-steps/shape.cpp) unchanged.
Separate four-vCPU, 1-GiB KVM guests test 138 immutable private arrays with
0–128 properties and names through 4,095 bytes. Cases include NULL arrays,
empty names, first/middle/last/duplicate matches, unsigned bytes, an early
NULL-name sentinel, and a matching decoy after the sentinel. Unused length,
type and value fields contain unrelated data. Original native source and an
observation clone match an independent fixture model; every compiled read
prefix matches the separate native trace.

**Result.** Uncut rejects at instruction 18 after 117 processed instructions.
Both primitives and the sixteen-call group verify independently with the
1,000,000-instruction limit unchanged:

| Calls per entry | Processed instructions | Record bytes | Comparisons | Pending returns |
|---:|---:|---:|---:|---:|
| 1 | 314 | 200 | 138 | 53,819 |
| 16 | 377 | 200 | 138 | 3,327 |

All **276 separate-native/JIT comparisons** preserve **218,978 ordered reads**,
input bytes and the full returned property pointer or NULL, zero errors.
All 138 original native calls match the model. Native traces independently
recover 1,500 array and 52,319 string backedges, matching every single-step
phase. Pending keeps the result sentinel; complete and invalid re-entry
preserve the entire record and input image.

## Exact compiler shape for U

Cut `property_entry_get.bb.3 → property_entry_get.bb.2` (phase 1) after a
failed comparison, the 32-byte property advance, the next name-pointer read
and the non-NULL test. Save the advanced property and already-read name.
Resume the comparison header with that pair; do not reread the name field.
The NULL-name edge remains a forward exit, never a pending return.

Cut `strcmp.bb.3.i → strcmp.bb.1.i` (phase 2) after equal nonzero bytes and
both byte-pointer advances. Save the current property plus both advanced
comparison cursors and exit values. Resume that comparison, rather than
advancing the array or restarting the name. Mismatch and equal-NUL exits
continue into the source's property selection. A positive match returns
before any next-property read.

The unchanged record has 25 full-width cells: 0 unused, 1 property-array
pointer, 2 requested name, 3 unused, 4 phase, 5 returned pointer, then nineteen
cross-block SSA values. They retain captured arguments, current/next property,
loaded name pointer, both byte cursors and original PHI/exit values. Predecessor
stores occur before each pending return. Completion writes cell 5, sets phase
3 and returns 1; pending returns 0; complete returns 1 unchanged; invalid/NULL
record returns 2. Sixteen ordinary finite calls share an entry. No carried-state
encoding, input clamp or source-work bound is added.
[Exact boundaries](boundaries.csv).

**What it teaches.** Advancing an array can include a source read before the
backedge. Retaining only the pointer and rereading the name would move that
read across suspension. A NULL name terminates this array; it is not a missing
name to skip. Empty strings and unused value fields do not change that rule.

[Analysis](analysis.md), [measurements](measurements.csv), [cases](cases.csv),
[native controls](native.csv), [native edges](native-edges.csv),
[selection](priority.csv), [attempts](attempts.csv).
Raw is compressed under `results/proto-property-entry-20261013-preflight/`
and `results/proto-property-entry-20261013-01/`. First builds/guests pass.

Actual image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0/binutils
2.42, SHA256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
It differs from WK's current L1 image; stock verifier/JIT semantics and limits
are unchanged. Checked private byte/field readers leave live object authority,
lifetime and compiled re-entry open. No new KOperation, native registration,
product rule, whole-image batch or WK admission gain.

```sh
python3 experiments/proto/archive/loops/property-entry-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/property-entry-verified-steps/extract.py --raw results/<fresh-run>
```

Use `--source <retained-source.bc.gz>` after preflight retirement. Python
orchestrates/reports; LLVM transforms and libbpf control are C++.
