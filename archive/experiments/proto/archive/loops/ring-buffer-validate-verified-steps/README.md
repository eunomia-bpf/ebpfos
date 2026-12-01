# Ring-buffer record validation with separately verified steps

## Question

Can the compiler cut `rb_validate_buffer` between variable-length records
without repeating its volatile commit read, losing timestamp state, or
changing the original malformed-length and backward-time checks?

WK's completed `wk-20261013T184705Z` rejects this body with `loop_bound` on
841 overlapping BusyBox paths. The leading blockers already have measured
prototype READMEs; this validator has no previous measured README. It also
appears in WK's complete BusyBox worklist. [Selection](priority.csv).
This is a record parser; it adds no memory-copy routine, native entry or
KOperation.

## Setup

The scoped extractor reads canonical LLVM 18.1.3 IR in place. The first
member-list guess includes `rb_read_data_buffer`, but optimization already
inlined it and extraction refuses that absent definition. Root-only
inspection finds the actual remaining `rb_event_length` call; the final
selected module retains both real bodies. The canonical root's physical
signature is `i32(ptr)`: its unused source CPU argument is already removed.
No source CPU result or external timestamp output is invented.

The native root keeps its Linux body and ordinary call to the real length
helper, with an exported C boundary for the controller. A native observation
clone and the BPF forms inline that same length body. C++ LLVM code observes
source reads through ordered fixture calls, then reuses the existing generic
SSA/PHI spill and loop-edge cut. No original alloca remains. Python runs tools
and guests and extracts reports; it does not transform IR.

The native and compiled forms run separately in four-vCPU KVM guests with
the existing diagnostic image SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`:
Linux `7.1.8-00269-gb809cfaaf37b-dirty`, build #63, Clang/LLVM 18.1.3 and
QEMU 8.2.2. This is a different image from WK's recorded L1 run. Stock
instruction analysis, limits and JIT remain unchanged. The logs name
independent `rb_validate_step` checks and the independent sixteen-call group
check.

Private page fixtures use the actual source offsets: page timestamp 0,
64-bit commit counter 8, data 16; record header 0 and length/time word 4.
Each allocation contains 8,192 data bytes plus spare readable storage. The
2,304 cases combine 0/1/2/7/17/63 records, sixteen encodings, six initial
timestamps, and exact / one-byte-short / four-byte-short / negative signed
commit tails. Alternating cases also set unused high commit bits to test
the source's truncation to signed 32-bit tail.

Encodings cover small and large fixed data, variable data, uncounted padding,
counted padding, time extensions, absolute timestamps, mixed records, null
padding, overlong records, zero/wrapped/negative lengths and backward time.
The six timestamps exercise zero high bits, restored high bits, 59-bit
rollover and full-width unsigned overflow. Record starts remain aligned and
all source reads stay in the allocation, including malformed/truncated-tail
diagnostics. Successful parsing does not certify that a synthetic malformed
fixture is a valid producer encoding.

## Exact transformation for workstream U

`shape.cpp` labels blocks in source order before inlining; these labels
describe the measured edge rather than select a product rule. There is one
source loop. Its header is **`rb_validate_buffer.bb.2`**, and its latch is
**`rb_validate_buffer.bb.12`**.

1. Phase 0 captures the page pointer. Source `bb.0` reads the **volatile
   64-bit commit counter once**, truncates it to the source's signed 32-bit
   `tail`, and returns 0 immediately when `tail <= 0`. For positive tail,
   `bb.1` samples the page timestamp once, computes the data base, and
   initializes record offset and event count to zero.
2. `bb.2` addresses `data + offset` and executes the real length helper.
   Its result stays 32-bit: array length plus four wraps exactly as in the
   original IR. The source checks **signed `len <= 0` and
   `len > tail - offset`** before the second header read and record handling.
   Either failed check takes the original error exit with `-1`.
3. Successful records retain the source distinctions: time extension adds
   the decoded delta; absolute time restores the previous timestamp's high
   five bits, adds `2^59` when required, and rejects if the corrected value
   is still smaller than the previous timestamp. Padding with delta 1 adds
   neither time nor event count. Other data/padding increments count and
   adds the header delta. No source check is removed or postponed.
4. **Cut only the taken `bb.12 → bb.2` edge.** The latch first computes the
   next offset with the source 32-bit addition and compares it with the
   captured signed tail. It stores next offset, event count, full timestamp
   and the source exit PHI before the cut. When next offset is below tail,
   store phase 1 and return pending (status 0). Otherwise use the ordinary
   source exit immediately.
5. Phase 1 dispatches directly to `bb.2`. It resumes the length-helper header
   read at **saved data base + saved next offset**. It keeps the captured
   tail, event count and full timestamp. It repeats neither commit sampling
   nor initial timestamp sampling, and does not process the previous record
   again. Invalid length or backward time still completes with `-1` even
   after earlier pending returns.
6. Source exit `bb.13` stores the source `i32` result into word 5, zero
   extended (`0xffffffff` represents `-1`), stores phase 2 and returns status
   1. Phase 2 and invalid phases return status 1/2 without changing state.
   NULL-state handling is present but was not separately executed.

The measured conservative record has **39 eight-byte words / 312 bytes**,
including 33 SSA/PHI spills. Required carried source values are:

| Word | Value and width |
|---|---|
| 0 / 6 | Original / captured page pointer |
| 4 / 5 | Phase / source `i32` result represented in a 64-bit cell |
| **7** | **Captured signed 32-bit tail, stored with its low bits preserved** |
| **9** | **Data base pointer, computed once as page + 16** |
| **26** | **32-bit offset PHI, replaced with next offset at the latch** |
| **27** | **32-bit event-count PHI after the completed record** |
| **28** | **Full 64-bit timestamp PHI after the completed record** |
| 32 / 33 | Timestamp / count selected by the record-handling exit PHIs |
| 34 | Original return-value PHI: 0, event count, or `-1` |
| 35 / 36 / 37 / 38 | Cross-block timestamp / count / offset / length reloads |

[Every physical word and emitted stored value](saved-state.csv) records the
other conservative temporaries, including length-helper PHIs and absolute
timestamp correction. Narrow values reload through their original `i32`
type; the timestamp is not truncated. A smaller record is unmeasured.

The source already checks positive advancement within its remaining tail.
This prototype inserts no recovered bound or traversal cap: it measures a
back-edge cut. Each step has no loop. The sixteen-call group uses ordinary
calls and stops on non-pending status. Re-entry continues until the source
exit. The controller's 65,536-call diagnostic ceiling reports failure rather
than returning a partial event count.

Live compilation must keep the data pointer's typed extent and the source
page lifetime/context through every suspension. Reloading commit would
change the parser's source snapshot. This static fixture does not measure
a concurrently modified page or implement live continuation scheduling.

## Result

| Form | Stock fixture result | Processed instructions | Comparisons |
|---|---|---:|---:|
| Unsplit source control | Sequence of 8,193 jumps is too complex | 61,005 | Unexecuted |
| One saved step | Admitted | 422 | 2,304 |
| Sixteen saved steps | Step and group independently admitted | 503 | 2,304 |

The unchanged processed-instruction limit is 1,000,000; the jump limit is
unchanged. **4,608** compiled comparisons preserve **121,984** ordered reads,
all input bytes and all original success/error results, with **zero errors**.
No source input writes occur. Every pending trace matches a native prefix,
the input stays unchanged, and the answer cell remains a sentinel until the
source exit. Final result, repeated-completion and invalid-phase controls
also pass.

The extract independently reads the retained native access stream, recovers
**22,836** back edges and matches them exactly to single-step suspensions.
The group suspends 1,068 times. Maximum observed suspensions are 62 / 3;
they are coverage, not a new bound on Linux. The original WK rejection is
`loop_bound`; this observation-adapter control instead reaches
`verifier_limit`. Both verdicts are retained without treating them as the
same unchanged source admission experiment.

[Analysis](analysis.md), [measurements](measurements.csv),
[cut](boundaries.csv), [encoding coverage](coverage.csv),
[native edge recovery](native-edges.csv), [comparisons](cases.csv),
[setup attempts](attempts.csv).

## What it teaches

Cut after a complete record's checks and state updates, carrying the sampled
tail, next offset, count and full timestamp. That placement makes each proof
small while preserving a later malformed-record error and the timestamp
history used to detect backward time. Resuming from the page prefix or
resetting time/count would change the result.

This is admission and execution evidence for private bounded observation
storage. It supplies no live flexible-array pointer proof, page-lifetime
proof or original WK admission gain. Original/closure/BusyBox boot gains are
**zero measured**; WK remains the only whole-image-run workstream. No product path,
native-set entry, verifier check or limit changes, and no KOperation is built.

## Reproduce

```sh
python3 experiments/proto/archive/loops/ring-buffer-validate-verified-steps/run.py \
  --out results/proto-ring-buffer-validate-new \
  --linker /path/to/current/wk/linker
python3 experiments/proto/archive/loops/ring-buffer-validate-verified-steps/extract.py \
  --raw results/proto-ring-buffer-validate-new
```

The measured pair used `--source
results/proto-ring-buffer-validate-20261013-preflight/source.bc.gz` after the
scoped extraction. Canonical IR/BTF/images are read in place. Raw snapshots,
derived IR/objects, tool and guest logs remain compressed in the cited result
directories; no whole-image batch runs here.
