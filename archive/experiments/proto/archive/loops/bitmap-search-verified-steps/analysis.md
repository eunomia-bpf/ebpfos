# Bitmap search loop result

The reported run is
`results/proto-bitmap-search-verified-steps-20261011-05/`. Both separate guest
controllers return zero. Raw retains frozen C++ dependencies, generated IR,
objects, source/read observations, disassembly, stack sizes, verifier streams,
KVM commands and complete serial output. LLVM/Clang 18.1.3, BPF v3, QEMU 8.2.2,
KVM/four CPUs/1 GiB. Both guests use existing Linux 7.1.8
`b809cfaaf37b-dirty` #63, GCC 13.3.0, built October 3. This is the stock
verifier in the diagnostic image, not WK's current L1 context. The command
records include the actual image hash; images and canonical IR/BTF are never
copied. Native execution is a compiled Linux leaf function in userspace
inside its separate native Linux KVM guest, not kernel bitmap callers.

WK `175901` ranks `_find_next_bit` third in the selected core loop/complexity
list, reaching 12,277 compiled callers in the recorded graph. The parser's
[priority CSV](../integer-parser-verified-steps/priority.csv) preserves it.
These overlapping sets include other blockers; this is not an isolated gain
prediction. The earlier [bitmap word-loop control](../../../../../../experiments/proto/archive/loops/bitmap-word-loop/README.md)
only loaded a bounded caller contract and never executed it. This prototype
answers the remaining unrestricted returning-step question. It introduces
no caller extent guard, mask, finite-source rewrite or verifier budget change.

Native source is extracted by name from WK `210138`'s prepared module.
BPF input is the saved 8,396-byte compiler-lowered unit retained as
`results/proto-bitmap-word-loop-20261011/input-unit.bc.gz`, from WK `002309`
with cached compilation origin `wk-20261010T222602Z`. It already contains the
real word-read sites and lowered bit-scan arithmetic. The source and lowered
input identities are distinct and recorded in `input.json.gz`. The paired
unsplit/cut controls share this same lowered unit and diagnostic reader;
no compiler-wide before/after attribution is made across WK snapshots.

The C++ cut uses LLVM loops and dominance information, spills PHIs and values
used across blocks, and redirects the sole loop backedge to a pending return.
Resumption enters the original header; source exits save the full-width bit
position and mark completion. Twenty-one 64-bit slots include six adapter
slots and fifteen spill slots. The source's initial word mask, subsequent word
loads, bit scan, final minimum with `nbits`, and exits remain. The record uses
168 bytes; source and group frames are zero stack bytes, while the diagnostic
reader uses eight. The sixteen-call group calls the same primitive and stops
at completion. Userspace test-run calls provide re-entry until the source
finishes. No compiled kernel dispatcher is supplied.

| Calls per entry | Loaded slots / JIT bytes | Processed / states | Pending returns | Test-run calls | Word reads |
|---:|---:|---:|---:|---:|---:|
| 1 | 183 / 889 | 288 / 24 | 35,835 | 39,519 | 36,940 |
| 16 | 246 / 1,174 | 351 / 32 | 2,107 | 5,791 | 36,940 |

The unsplit load returns -EINVAL with `infinite loop detected at insn 42`,
638 processed instructions and 37 states. Failed-load translated/JIT sizes
are unavailable; CSV zeros indicate missing measurements. Both cuts have
named independent `bitmap_search_step` successes; the sixteen-call group
also has its own success under the shared helper's name `parser_group_16`.
All processed-instruction limits remain 1,000,000. Group work is small because
its primitive is checked independently; the count includes the entry, reader,
group and primitive, rather than isolated loop work.

All 1,228 uninstrumented native original results match a bit-by-bit model.
A second native clone records the actual read schedule and matches both the
original and that model. Every JIT comparison matches the native position,
read count and ordered word indices. Checks include untouched inputs and
complete/invalid phases. Total: 2,456 completions, 73,880 word reads and
45,310 test-run calls; all seven error columns are zero. Counts cover 0–65,536
bits, partial words, empty/full/final/outside-tail patterns, every bit of two
words, unrestricted starts including UINT64_MAX, and deterministic random
maps. Three huge scalar extents (2^32, 2^63 and UINT64_MAX) either find a mapped
first-word answer or exit before reading; no huge backing allocation is made.
The largest tested scan reads 1,024 words. This finite set is not an all-input
functional proof or an arbitrary live kernel object/lifetime contract.

The diagnostic replaces each word-read helper call with a nofault kernel
read and records its word index. No read fails on these valid mapped inputs.
A bound on the trace buffer protects diagnostic storage and does not bound
source progress. Carried bitmap addresses are scalars; their original type,
extent, lifetime and fault behavior remain obligations. Concurrent mutation,
CPU/IRQ/locking preservation and the compiled re-entry runtime are untested.
There are no timings, product edits or whole-image admissions.

All earlier attempts remain separately named in `attempts.csv`:

- `results/proto-bitmap-search-verified-steps-20261011-01/` stops during host
  construction (-6): the old source still references its reader after the
  adapter is cloned. Removing that dead original before adapting the reader
  repairs construction. A duplicate module insertion after `CloneFunction`
  is also removed before native construction; it never executes.
- `results/proto-bitmap-search-verified-steps-20261011-02/` completes native
  tests but rejects both offered objects. Trace arithmetic subtracts a typed
  map pointer from an encoded address; the primitive also loses the type of
  its spilled interior record pointer. No BPF entry executes.
- `results/proto-bitmap-search-verified-steps-20261011-03/` uses two scalar
  addresses for the diagnostic trace; unsplit now reaches its real loop
  refusal. The primitive still rejects its scalar reload after 21 processed
  instructions; no BPF entry executes.
- `results/proto-bitmap-search-verified-steps-20261011-04/` uses the record
  argument directly for the encoded-address tail, preserving its type and
  reducing the record from 176 to 168 bytes. All loads/comparisons complete,
  but review finds `nofree` inherited on the effectful native observation
  clone. The final attempt drops the clone's old attributes. Uninstrumented
  native source facts remain. All three BPF objects and every native output
  are byte-identical between attempts four and five; only five is reported.

The record-pointer repair is a fixture adapter choice, not a general typed
pointer-storage implementation. A compiler cutting arbitrary Linux functions
must preserve or reconstruct typed record-relative addresses and carry genuine
source pointers with their type and lifetime. Giving scalar bits a pointer
type would bypass the actual rejected obligation; no such repair is used.
