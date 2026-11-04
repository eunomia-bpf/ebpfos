# Preserve aligned bitmap search through three loop cuts

## Question

Can the unchanged loop cut admit `bitmap_find_next_zero_area_off`, retaining
alignment arithmetic and restart after the first occupied bit?
The deadline-task prototype listed this next. Completed native-aware WK
`212637Z` records a jump-limit blocker on **843 overlapping BusyBox paths**;
[priority.csv](priority.csv) retains that current selection. Existing prototype
READMEs contain no measured aligned-area search. Earlier individual bit scans
do not answer its outer restart or oversized-end return behavior.

## Setup

One recursive extraction reads canonical LLVM 18.1.3 IR in place. C++ inlines
the actual `_find_next_zero_bit` and `_find_next_bit`. An existing frozen WK
assembly pass decodes their two register TZCNT sites; the existing committed
integer zero-count pass expands both into ordinary operations. Native original
and observation bodies retain real TZCNT. No new lowering, KOperation,
registration, product rule, source bound or carried-state encoding is added.
The resulting source unit has one outer loop and two nested word scans.

Separate four-vCPU, 1-GiB KVM guests run 1,152 requests. An independent
bit-by-bit model chooses zeroes, checks candidate ranges and applies the
source's unsigned alignment expression; it uses no word masks or bit-scan
instruction. The observation body records original word reads and matches the
original result before supplying the ordered oracle. Compiled readers consume
the same private bitmap bytes. No whole-image batch runs.

Plans cover extents 0–4,096 bits, partial words, all-zero/all-one/alternating
and patterned maps, start beyond extent, zero-length requests, alignment masks
through 127, large offsets and the full unsigned i32 request width. Thirty-six
finite source-arithmetic diagnostics use very large masks on all-zero maps;
they are distinct from usable allocation requests. They test unsigned wrap,
not termination of every possible tuple. Padding bits are poisoned with ones.

All six physical arguments remain. State cells 0–3 supply bitmap pointer,
size, start and the request's low 32 bits. The two remaining arguments are
read-only words at input offsets 0/8, captured on phase zero; bitmap bytes begin
at offset 64. This private request transport avoids treating phase/result cells
as source arguments. It is not a product caller ABI or a live field contract.

## Result

| Form | Admission / processed instructions | Comparisons | Pending returns |
|---|---|---:|---:|
| Uncut | 8,193-jump limit; 71,388 processed | unrun | unrun |
| One step per entry | admitted; 676 processed | 1,152 | 28,778 |
| Sixteen steps per entry | admitted; 739 processed | 1,152 | 1,627 |

Both returning forms have complete named global checks, with the
1,000,000-instruction limit unchanged. They use 386/449 BPF slots and
1,951/2,236 JIT bytes. All **2,304 comparisons and 114,054 ordered reads** match
separate native execution, zero errors. All **1,152 original calls** and
observation calls match the bit-by-bit model; source bytes stay unchanged.

Native traces independently recover **25,914 restarts**, **2,853 full-word
continuations in zero search** and **11 empty-word continuations in set search**,
matching every single-step phase. There are 589 oversized-end exits and 113
requests with observed alignment/end arithmetic wrap; sixteen return high-bit
u64 patterns. Zero-length requests perform no range scan. Partial-word minimums
and source return of the proposed end, rather than just extent, remain intact.

Two explicit finite diagnostics matter: case 1138 starts at 64 but returns 0
with `align_mask=UINT64_MAX`, offset 0; case 1144 uses offset 1 and returns
`UINT64_MAX` after proposed end wraps to zero. Both match original Linux and
both returning forms. These are not claims that normal allocation callers
supply such masks or that every wrap case terminates.

All 30,405 pending prefixes preserve the result sentinel and ordered reads.
Maximum pending returns are 2,048 versus 128; completion is never truncated.
Done and invalid-phase re-entry preserve entire record/input. The diagnostic
map is 398,368 bytes, mostly traces, not a runtime state-size measurement.

Actual image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42; SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM 18.1.3, BPF `v3`. This existing dirty image differs from pristine upstream
and WK's current L1 image; verifier/JIT and budgets are unchanged. The existing
assembly plugin is retained from the deadline prototype, SHA256
`f706062809b8fd5206cef49d74ec7adc4f570f3eb4e85342a83d3e233dbe898d`;
committed zero-count sources/headers and their pin are frozen in raw.

## Exact compiler shape for U

Cut only these taken source backedges, after predecessor/PHI stores:

- Original block `18`, after the real set scan (`_find_next_bit.exit`), finds
  `i < end`, computes `start = i + 1` and enters block `10`
  (`bitmap_find_next_zero_area_off.bb.1`), phase 1. A range without an occupied
  bit completes with the aligned index. `end > size` completes with that end.
- Zero-scan block `20` (`_find_next_zero_bit.bb.4.i`) reads an all-one word and
  enters `.preheader` (`.bb.3.i`), phase 2. Other words finish that scan.
- Set-scan block `19` (`_find_next_bit.bb.4.i`) reads a zero word and enters
  `.preheader` (`.bb.3.i`), phase 3. Other words finish that scan.

Outer depth is 1; each scan is depth 2. Phase 1 restarts zero search from the
saved occupied-bit-plus-one position, retaining size/request/alignment values.
Phases 2/3 retain that scan's current word index and limit; the header increments
and checks extent before reading the next word. They do not repeat the first
partial-word mask or the outer alignment calculation. Initial empty/full first
words enter a scan header normally, without pending until a taken backedge.

The unchanged record has **44 cells/352 bytes**. Cells 0–3 supply the first
four arguments; 4 is phase, 5 is answer. Thirty-eight full-width demoted cells
retain captured parameters, precomputed alignment sum/complement, restart
position, current scan indices, aligned candidate/end, word/scan exit values,
PHIs and selected result. Original u64 wrapping arithmetic and i32 request
zero-extension remain intact; the two read-only tail arguments do not reload
on resumption. No carried-state representation is refined.

Phase 0 captures the request. Dispatch resumes a saved header. Completion
stores the u64 result, sets phase 4 and returns 1. Pending returns 0; already
done returns 1; NULL/invalid record returns 2. Sixteen finite ordinary calls
share an entry; this supplies no source termination bound.

## What it teaches

An occupied bit triggers a fresh aligned attempt, while an empty/full word
continues only its current scan. Keeping separate phases preserves this
hierarchy. The result may be the proposed oversized end. Source alignment
expressions also wrap: syntactic dependence on the prior index is insufficient
to prove monotonic progress. The existing
[progress lesson](../../../../../archive/lessons/ssa-dependence-versus-loop-progress.md)
records the executed finite counterexamples without claiming a general proof.

WK raw retired during setup; selection reads its retained compact archive and
existing lowering artifacts are reused/rebuilt from frozen sources. This is
recorded in [attempts](attempts.csv), separate from completed builds/guests.
Private bitmap lifetime, caller range/alignment contracts, typed memory authority
and compiled runtime entry remain open. No whole-image gain, BusyBox execution
or timing is claimed. Next current scheduler candidate: `__dequeue_entity`,
subject to re-ranking and existing measurements.

[Analysis](analysis.md), [measurements](measurements.csv), [cases](cases.csv),
[native](native.csv), [coverage](coverage.csv), [native edges](native-edges.csv),
[boundaries](boundaries.csv), [attempts](attempts.csv), [priority](priority.csv).
Compressed raw: `results/proto-bitmap-area-20261013-preflight/` and `-01/`.

```sh
python3 experiments/proto/archive/loops/bitmap-area-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/bitmap-area-verified-steps/extract.py --raw results/<fresh-run>
```

The runner reuses the compressed selected extraction and existing assembly
plugin, and builds only the selected unit and existing integer pass. Canonical
IR/BTF/images are never copied. Python orchestrates/reports; C++ transforms
LLVM and controls libbpf. Expanded work is removed; raw stays compressed.
