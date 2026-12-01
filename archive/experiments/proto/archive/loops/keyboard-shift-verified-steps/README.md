# Keyboard bitmap scan with separately verified steps

## Question

Can the compiler split `do_compute_shiftstate` across its selected-key loop
and its bitmap helper's empty-word loop while preserving the once-only
clearing, the sampled key-table pointer, and every accumulated counter write?

WK's completed `wk-20261013T184705Z` records `loop_bound` on this function,
which lies on **841 overlapping BusyBox paths** and in the complete BusyBox
worklist. The leading blockers already have prototype READMEs; this function
has no previous measured README. The earlier bitmap-search prototype measured
the helper alone. This question concerns its real caller's mutable fields
and nested resumption. [Selection](priority.csv).

## Setup

The scoped extractor reads canonical LLVM 18.1.3 IR in place and retains the
real keyboard function plus `_find_next_bit`. Native Linux keeps its original
zero-argument, void body, ordinary helper call and bit-count instruction.
Its four source globals have private fixture backing with their exact source
sizes: `shift_state` 4 bytes, `shift_down` 9, `key_maps` 2,048 and `key_down`
96. The source body is unchanged; the globals' definitions become declarations
bound to those fixture inputs. The selected 256-entry key table is separate
private backing, supplied through `key_maps[0]`.

C++ LLVM code creates an access-observed native clone, and inlines the same
real helper for the clone and BPF forms. It replaces source reads/writes with
ordered fixture observations. The original fixed nine-byte zeroing intrinsic
is one observed source operation, lowered to fixed map stores; it is not
claimed atomic and native machine-store order inside it is unmeasured. No
general memory-copy transformation is studied.

The existing frozen `assembly.so` LLVM pass lowers the helper's one bit-count
instruction to `llvm.cttz`; the existing `cttz.so` pass expands that one
intrinsic to integer operations. Both binaries and their outputs are retained.
The logs report `P_X86_LOWER changed=1 unmapped=0` and
`CTTZ_LOWERING lowered=1 ctlz=0`. No new machine rule, KOperation or native
entry is built. These same preparations apply to all three BPF forms.
The unchanged generic SSA/PHI spilling pass then cuts both loop back edges.
Python only orchestrates and extracts reports.

The native and compiled forms run in **separate four-vCPU KVM guests** with
the existing image SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`:
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, Clang/LLVM 18.1.3 and QEMU 8.2.2.
It differs from WK's recorded L1 image. Stock instruction analysis, limits
and JIT stay unchanged. The logs independently check `shift_compute_step`
and, for sixteen calls, `parser_group_16`.

The 5,376 cases combine 336 bitmaps, eight key-table patterns and two initial
counter/shift states. Bitmaps include every single bit 0–255, empty, dense,
even/odd, word boundaries, sparse/random shapes and set bits 256–767 outside
the source scan. Tables cover unmatched symbols, `KT_SHIFT`, `KT_SLOCK`,
mixed types, `K_CAPSSHIFT` remapping and rejected symbols with value 255.
Accepted symbol values respect the source nine-counter array. Initial states
are zero or nonzero counters/shift bits, so repeating the clear loses real
accumulated effects and is observable. Native original results and observed
clone results match an independent fixture model on all input bytes.

## Exact transformation for workstream U

Blocks are numbered in source order before inlining; their names describe
these measured edges, not a product rule.

**Prefix, phase 0.** `do_compute_shiftstate.bb.0` sets the 32-bit shift mask
to zero, clears nine counter bytes, then samples `key_maps[0]` once. The outer
PHIs start with shift accumulator 0 and next-key index 0. The source helper
receives the original constant **256-bit extent**. This is the Linux bound,
not an added compiler work cap.

**Cut 1: `do_compute_shiftstate.bb.4 → do_compute_shiftstate.bb.1`.**
The edge is unconditional after one selected key. The key symbol is read
through the sampled table. Unmatched types skip counter access. Shift/lock
types retain the value-8-to-value-0 remapping, the source eight-bit increment
(including wrap), and the 32-bit accumulated shift-mask store. The latch
stores the selected shift PHI and **selected bit + 1** next-key PHI before
storing phase 1 and returning pending (status 0).

Phase 1 resumes directly at `bb.1`, retaining the key-table pointer and shift
accumulator. It applies the source low-32-bit mask to the saved next-key index
and runs the next bitmap search. It neither clears counters nor samples the
table again. **The last selected key also takes this cut**: selecting bit 255
saves 256, and the next entry reaches the source exit without another bitmap
read. No key iteration is shortened to make the proof fit.

**Cut 2: `_find_next_bit.bb.4.i → _find_next_bit.bb.3.i`.**
The initial search word is read and masked at its source starting bit. An
empty initial word enters the helper loop without a cut. Its header `bb.3.i`
increments the word index and checks the original `index * 64 < 256` bound
before reading another word in `bb.4.i`. Only a newly read **zero** word takes
the back edge. Save that just-examined word index and its PHI stores, then
store phase 2 and return pending.

Phase 2 resumes at `bb.3.i`, advances from the already examined empty word
and checks the bound before any next read. It does not reread that empty
word, apply the initial partial-word mask again, or restart the outer scan.
The sampled key table and the caller's current shift accumulator survive this
nested suspension. In particular, a zero word at index 3 can suspend; the
next entry checks index 4 and ends that search without an out-of-range read.
A nonzero word returns the original bit-count result to the caller.

**Completion.** A helper result outside the original selected-key range takes
the source void exit. Store diagnostic completion 0 in word 5, phase 3 in
word 4 and return status 1. This diagnostic cell is **not a Linux return
value**. Observable source results are the counter bytes and shift mask.
Repeated phase 3 and invalid phases return status 1/2 without changing state.
NULL-state handling exists but was not separately executed.

The measured record is **27 eight-byte words / 216 bytes**, with 21 SSA/PHI
spills. [All physical cells and emitted stored values](saved-state.csv):

| Word | Meaning |
|---|---|
| 0–3 | Unused; the source takes no arguments |
| 4 / 5 | Phase / diagnostic completion for a void source |
| **6** | **Sampled key-table pointer** |
| 7 | Source low-32-bit start index for the current helper search |
| 8 / 9 / 10 | Initial word index / masked word / base bit index |
| 11 / 12 / 13 | Next word index / base bit index / newly loaded word |
| 14 / 15 / 16 / 17 | Selected bit / raw symbol / new shift mask / selected bit + 1 |
| **18 / 19** | **Outer PHIs: 32-bit shift accumulator / next-key index** |
| **20** | **Inner PHI: most recently examined bitmap word index** |
| 21 / 22 / 23 | Selected word base / nonzero word / helper result or 256 |
| 24 | Shift accumulator selected after the current key |
| **25** | **Cross-block reload of outer shift PHI, retained through nested search** |
| 26 | Cross-block reload of helper result |

Each step has no loop. The sixteen-call group uses ordinary calls to the
independently checked step and stops on a non-pending status. Re-entry
continues until the source exit; sixteen never truncates the scan. The
controller's 65,536-call diagnostic ceiling reports failure rather than
returning a partial shift mask. A smaller spill record is unmeasured.

Live compilation must preserve typed key-table/bitmap pointers, the source
field writes and the caller's `kbd_event_lock` protection across the whole
invocation. Published counter writes remain visible across pending returns;
they are not buffered, undone or repeated. This fixture supplies private
storage, not live keyboard locking or continuation scheduling.

## Result

| Form | Stock fixture result | Processed instructions | Compiled comparisons |
|---|---|---:|---:|
| Unsplit control | Exceeds unchanged 1,000,000 limit | 1,000,001 | Unexecuted |
| One saved step | Admitted | 751 | 5,376 |
| Sixteen saved steps | Step and group independently admitted | 814 | 5,376 |

All **10,752** compiled comparisons preserve **544,780** ordered source
accesses and **176,264** observed writes, with **zero errors**. Every pending
input matches replay of the native write prefix, its trace matches the native
prefix, and the completion cell keeps its sentinel until the source exit.
All final input bytes, repeat-completion and invalid-phase controls pass.

Independent extraction of the native stream recovers **59,856 selected-key
edges** and **9,312 empty-word edges**, exactly matching the single-step phase
counts. The group suspends 3,104 times. Maximum observed suspensions are
256 / 16. Source counter wrap is retained: 256 matching keys can leave counter
0 at zero while shift bit 0 stays set. The original constant scan ignores
bitmap bits above 255. [Coverage](coverage.csv).

WK retains its original `loop_bound` verdict. This observation-adapter
control instead reaches the total instruction limit; the two are not an
unchanged-original admission comparison. [Measurements](measurements.csv),
[boundaries](boundaries.csv), [native edges](native-edges.csv),
[comparison extract](cases.csv), [attempts](attempts.csv), [analysis](analysis.md).

## What it teaches

For this nested bitmap scan, cut after selected-key effects and after an
empty-word read. Save both loop cursors and the caller's cross-block shift
value. That placement retains source byte-counter wrap, partial field writes,
and once-only initialization while keeping both proofs small. Saving only
the current helper cursor would lose caller state on nested resumption.

These are private-storage admission and execution results. Scalar fixture
addresses and checked observation adapters do not establish live typed-object
admission or locking. Original/closure/BusyBox boot gains are **zero measured**.
No product path, native-set entry, verifier check or limit changes. WK remains
the only full-run workstream; no KOperation is added.

## Reproduce

```sh
python3 experiments/proto/archive/loops/keyboard-shift-verified-steps/run.py \
  --out results/proto-keyboard-shift-new \
  --linker /path/to/current/wk/linker \
  --assembly /path/to/retained/assembly.so \
  --cttz /path/to/retained/cttz.so
python3 experiments/proto/archive/loops/keyboard-shift-verified-steps/extract.py \
  --raw results/proto-keyboard-shift-new
```

The measured run uses `--source
results/proto-keyboard-shift-20261013-preflight/source.bc.gz` after scoped
extraction. Canonical IR/BTF/images are read in place. Raw sources, selected
IR, objects, compiler plugins, guest outputs and logs remain compressed under
the cited result directories. No whole-image batch runs.
