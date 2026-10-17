# Event-file lookup across list and string loops

**Question.** Can the unchanged loop split admit canonical
`__find_event_file`, preserving its selected name, event-before-system
comparison and first matching list entry? Completed WK `084455Z` records
its loop rejection on **838 overlapping BusyBox paths**. The larger blockers
and prior next-layer targets already have measurements; this function has none.

**Setup.** One recursive extraction reads canonical LLVM 18.1.3 IR in place.
C++ inlines both real Linux `strcmp` calls and applies the existing
[generic split](../integer-parser-verified-steps/shape.cpp) unchanged.
Separate four-vCPU, 1-GiB KVM guests run original native source and compiled
forms over 159 private circular-list requests: 0–128 nodes, names through
4,095 bytes, first/last/middle/duplicate matches, NULL names/classes/tracepoints,
event-only matches, empty identifiers and unsigned bytes. All three name
selector paths execute, including custom-name precedence when both selector
bits are set. The original and an observation clone match an independent
fixture model; every compiled read prefix matches that clone.

**Result.** The uncut form rejects at instruction 51 after 163 processed
instructions. Both primitives and the sixteen-call group verify independently,
with the 1,000,000-instruction limit unchanged:

| Calls per entry | Processed instructions | Record bytes | Comparisons | Pending returns |
|---:|---:|---:|---:|---:|
| 1 | 469 | 360 | 159 | 97,562 |
| 16 | 532 | 360 | 159 | 6,066 |

All **318 separate-native/JIT comparisons** preserve **405,886 ordered reads**,
unchanged input bytes and the complete returned pointer or NULL, zero errors.
All 159 original native calls match the model. Native traces independently
recover 1,361 list, 61,324 event-string and 34,877 system-string backedges;
these exactly match the single-step phases. Pending leaves the result sentinel
untouched; complete/invalid re-entry preserves the whole record and field image.

## Exact compiler shape for U

The labeled source after real-helper inlining has three cut edges:

| Phase | Cut edge | Resumption |
|---:|---|---|
| 1 | `__find_event_file.bb.10 → __find_event_file.bb.1` | Process the already-read next file after the list-head exit test |
| 2 | `strcmp.bb.3.i3 → strcmp.bb.1.i1` | Continue the event-name comparison at both advanced byte pointers |
| 3 | `strcmp.bb.3.i → strcmp.bb.1.i` | Continue the system-name comparison at both advanced byte pointers |

Each taken edge retains its predecessor/PHI stores and all source reads before
returning pending. Source mismatches, terminating bytes, the list sentinel and
the positive return remain forward exits. The first entry into a comparison
is not a cut. Resumption neither reselects the name nor rereads earlier fields.
An event mismatch advances the list without reading the system string; a
positive match returns before reading that file's next link.

The unchanged record has 45 full-width cells: cell 0 unused, 1 trace-array
pointer, 2 requested system, 3 requested event, 4 phase, 5 returned pointer,
then 39 demoted cross-block values. These include the captured list head,
current file/call/class/name, next file, both comparison cursors and their
merged exit values. Demotion retains the original SSA uses, including sibling
comparison and list exits. Completion writes cell 5, sets phase 4 and returns
1; pending returns 0; complete returns 1 unchanged; invalid/NULL returns 2.
Sixteen ordinary finite calls share an entry. No carried-state encoding or
source bound is refined. [Exact edges/counts](boundaries.csv).

**What it teaches.** A list lookup with two string filters requires distinct
continuation points. Resuming a system comparison at the event comparison
would replay reads and could lose the first-match exit. The name selector's
NULL exits and precedence also belong to the source behavior.

[Analysis](analysis.md), [measurements](measurements.csv), [cases](cases.csv),
[native controls](native.csv), [native edges](native-edges.csv),
[selection](priority.csv), [attempts](attempts.csv).
Raw is compressed under `results/proto-event-file-20261013-preflight/` and
`results/proto-event-file-20261013-01/`. First builds and both guests pass.

Actual image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0/binutils
2.42, SHA256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This differs from WK's current L1 image. Stock verifier/JIT semantics and
limits are unchanged. Checked private field readers leave live object typing,
lifetime, locking and compiled re-entry open. `find_event_file`'s additional
registration/enable checks are outside this source function. No product change,
new KOperation, native registration, full run or WK admission gain.

```sh
python3 experiments/proto/archive/loops/event-file-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/event-file-verified-steps/extract.py --raw results/<fresh-run>
```

Use `--source <retained-source.bc.gz>` after preflight retirement. Python
orchestrates/reports; LLVM transforms and libbpf control are C++.
