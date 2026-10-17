# Counted byte search with an exact first-match pointer

## Question

Can the unchanged generic loop cut admit Linux `memchr` while preserving
its counted byte reads, conversion of the integer character to a byte, and
the exact pointer to the first match?

WK `212637Z` records an 8,193-jump refusal and 843 overlapping BusyBox
closure paths. The direct trace has one `memory_open` event; its recorded
closure includes `memory_open → devkmsg_read → printk_get_next_message →
record_print_text → memchr`. The callee itself has no direct trace entry.
[priority.csv](priority.csv) retains the row and checked path. This is graph
reach, not 843 measured calls or a predicted admission gain. The selected
body is generic byte-search code, with no hardware or memory-copy operation.
No existing prototype README measures this function.

## Setup

Extract one canonical LLVM 18.1.3 leaf in place. C++ reuses the
[existing backedge cut](../integer-parser-verified-steps/shape.cpp), without
changing its full-width saved-state encoding. The selected body contains
no assembly and requires no new KOperation, native registration or source cap.

A native KVM guest runs the extracted original and an observation clone;
an independent forward byte model checks the returned pointer. A separate
BPF guest executes the JIT on identical private bytes. Every pending prefix
and completed trace matches native, including zero bytes. Final input images,
result sentinels and completed/invalid re-entry are checked. Native code
handles no compiled call.

The 1,226 inputs cover counted lengths 0–8,192, different starting offsets,
misses, first/middle/last matches, repeated matches and a matching byte only
just outside the extent. They include every target byte, positive and negative
integers with the same low byte, INT_MIN/INT_MAX and five NULL/zero-length
inputs. The source count remains unsigned 64-bit. Unlike a terminated string
comparison, this search continues across NUL bytes when the target differs.

## Result

| Calls per entry | Admission / processed instructions | BPF slots / JIT bytes | Comparisons / pending returns |
|---:|---|---|---|
| Uncut | 8,193-jump rejection; 106,515 | unrun | unrun |
| 1 | admitted; 131 | 97 / 524 | 1,226 / 249,299 |
| 16 | admitted; 194 | 160 / 809 | 1,226 / 15,120 |

Both returning forms independently verify `search_step`; the sixteen-call
group has a named independent check too. The limit remains 1,000,000 processed
instructions. All **2,452 compiled comparisons and 500,752 ordered byte reads**
match separate native execution, with zero result, prefix, input, access,
pending-result, completed-phase, invalid-phase or test-run errors.

All 256 character triples `byte`, `byte + 256`, `byte - 256` preserve the
same first pointer/read count. There are 1,077 hits and 149 misses per form.
Maximum pending returns are 8,192/512. A complete miss takes one further
entry to observe zero remaining count and publish NULL; source work is
never capped. Completed/invalid re-entry preserve the whole record and image.

Actual image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM 18.1.3/BPF `v3`, four-vCPU/1-GiB KVM. This dirty diagnostic image differs
from pristine upstream and WK's current L1 image; verifier/JIT/limits are
unchanged. No runtime timing or whole-image admission gain is claimed.

## Exact compiler shape for U

Cut only the nonmatching-byte edge from `memchr.bb.2` (original block `9`)
to `bb.1` (original block `5`). The body has computed count minus one
and cursor plus one, read the byte at the **old** cursor and found it unequal
to the target. Save the advanced pointer and decremented count as incoming
header values, select phase 1 and return pending.

Phase 1 resumes the zero-count test in `bb.1` before any read. If the final
byte failed, the saved count is already zero: resumption completes with NULL
without reading beyond the span. Otherwise it reads the next byte. It does
not restart the original address or replay an earlier read. A matching byte
keeps the normal exit and returns the old cursor, not the advanced pointer.
The initial zero-count exit remains normal and performs no source read.

The unchanged record has **17 cells/136 bytes**, including eleven demoted
cross-block values:

| Cells | Saved value |
|---|---|
| 0–2 | Input pointer, integer character packet, original 64-bit count |
| 3 / 4 / 5 | Unused wrapper cell / phase / completed pointer result |
| 6–9 | Captured input pointer, original 32-bit character bits, count, converted target byte |
| 10–11 | Decremented count and advanced pointer |
| 12–13 | Incoming loop count and pointer |
| 14–16 | Return-join pointer, re-spilled current pointer and count |

The shared two-pass SSA/PHI demotion saves incoming values before pending.
Phase 0 captures arguments and converts the character as the source does;
1 dispatches to the count test; 2 returns already complete. Pending returns 0
and leaves cell 5's result sentinel intact. Completion writes the source
pointer/NULL and phase 2, then returns 1. NULL record/invalid phase returns 2.
Internal join/spill cells are not the published result. Sixteen finite ordinary
calls group steps without changing the source count or verifier budgets.

## What it teaches

Counted search and terminated-string comparison need different exits.
Preserve character conversion and the pointer to the first matching byte;
do not stop at NUL or publish the post-increment cursor. A pending return can
carry zero remaining work while completion still lies at the next header.
The caller must resume until completion status, rather than infer completion
from a counter or test-driver ceiling.

The first compiled attempt admits both forms, but its inherited 4,096-entry
driver ceiling stops 24 long single-step requests. Their records correctly
remain pending; the driver then reports 88 error fields when it treats those
records as completed. The sixteen-call form completes all inputs. The retry
raises only that diagnostic ceiling to 32,768, reuses the completed native
oracle and completes both forms. Native input/observation code and the Linux
object are unchanged. BPF instructions/relocations are byte-identical; full
ELF bytes differ in per-run debug source paths. Repeated earlier completions
are not added to the final comparison count.

The private byte adapter and userspace re-entry establish no live Linux
pointer extent, lifetime, fault/concurrent-update contract or compiled runtime.
These finite inputs do not prove all 64-bit counts.

[Analysis](analysis.md), [measurements](measurements.csv), [comparisons](cases.csv),
[native observations](native.csv), [boundaries](boundaries.csv), [coverage](coverage.csv),
[character conversions](character-conversions.csv), [code comparison](code-comparison.csv),
[attempts](attempts.csv). Compressed raw: `results/proto-memchr-20261013-01/`
and `-02/`. Raw sources and actual failures remain separate.

```sh
python3 experiments/proto/archive/loops/memchr-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/memchr-verified-steps/extract.py --raw results/<completed-run> --failed results/<first-attempt>
```

WK selection reads the nested `212637Z` member in `results/wk-history.tar.gz`.
Canonical IR/BTF/images stay in place; C++ transforms LLVM and controls libbpf,
while Python orchestrates/reports. No whole-image batch or product edit.
