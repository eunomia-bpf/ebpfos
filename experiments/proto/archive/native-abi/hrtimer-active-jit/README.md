# Executing both timer retry paths

## Question

Do the returning forms of Linux `hrtimer_active` actually execute through the
stock BPF JIT and preserve the source's two different retry paths? Earlier
[compiled steps](../../../../../archive/experiments/proto/archive/loops/hrtimer-compiled-steps/README.md) measured admission and
native steps, but no BPF entry execution. This closes that execution gap;
it does not repeat the admission question or refine the saved-state encoding.
Completed WK `212637Z` records a loop-bound failure on an overlapping BusyBox
closure path; the direct trace contains three events. See [priority.csv](priority.csv).

## Setup

Extract just the canonical LLVM 18.1.3 function. Reuse the original C++ timer
cut and existing PAUSE/empty-barrier lowering without adding a KOperation.
Native Linux code runs separately in KVM, retaining its original assembly.
An observation clone runs deterministic writer schedules immediately before
source loads. The compiled guest uses the same schedules on private objects
with the original timer and clock-base field offsets. Each returning entry
checks the native read prefix, final input image and result. Stable initial
and final snapshots also run the uninstrumented original, 80 calls in total.

Forty schedules cover inactive, queued and running timers, odd sequences held
for 1/17/65/257 reads, sequence changes during validation, migration during
validation, and migration while waiting for the selected base's sequence.
A queued positive result can precede sequence validation, as in Linux.
The source has no imposed retry bound. Two additional compiled controls keep
the sequence odd through 64 entries and require pending with an untouched
result. Private field adapters establish no live timer-pointer authority.

## Result

| Calls per entry | Admission / processed instructions | BPF slots / JIT bytes | Comparisons / pending returns |
|---:|---|---|---|
| Uncut | infinite loop; 89 | unrun | unrun |
| 1 | admitted; 438 | 261 / 1,416 | 40 / 1,352 |
| 16 | admitted; 536 | 324 / 1,701 | 40 / 84 |

The stock limit remains 1,000,000 processed instructions. `timer_step` is
checked independently in both accepted forms; the sixteen-call function is
also checked independently. All **80 compiled comparisons, 3,136 ordered
reads and 1,436 pending returns** match the separate native schedules, with
zero result, read-prefix, input, adapter, resumption or test-run errors.
The single-call form exposes eight outer retries and 1,344 odd-sequence
retries. Sixteen calls hide the eight outer retries inside their entry;
they still perform exactly the same source reads.

Both permanently odd controls remain pending at phase 2, with the result
sentinel intact: 65/1,025 sequence reads and 66/1,026 total reads. This is
finite execution evidence about continuing work, not proof of termination.

Actual image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42; SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM 18.1.3 BPF `v3`, four-vCPU/1-GiB KVM. The dirty image differs from
pristine upstream and WK's current L1 image; verifier, JIT and limits are
unchanged. No full BusyBox closure admission follows from these private entries.

## Exact compiler shape for U

The unchanged [timer cut](../../loops/hrtimer-compiled-steps/shape.cpp) demotes PHIs
and cross-block values, then demotes the cross-block uses introduced by PHI
loads. It stores full-width cells and redirects only taken loop backedges
after predecessor stores and source effects. Source block names below are
assigned in original IR order, before cloning or demotion.

| Phase | Taken edge cut | Work on resumption |
|---:|---|---|
| 1 | `hrtimer_active.bb.7` (original `.backedge`) → `bb.1` (original block `4`) | Read `timer.base` again and start a fresh sequence attempt. The preceding validation already decided to retry. |
| 2 | `hrtimer_active.bb.2` (original `.preheader`) → itself | Repeat the wait hint and sequence read on the **previously selected base**. Do not reread `timer.base`. |

The record has **14 cells/112 bytes**, using the same encoding as the prior
prototype. Its current canonical body and observation loads differ from the
old prepared body; the changed size is not an encoding optimization.

| Cells | Saved value |
|---|---|
| 0 / 1 | Timer address / unused wrapper cell |
| 2 / 3 | Phase / completed Boolean result |
| 4–6 | Timer address, queued-byte address, timer-base field address |
| 7–8 | Selected base address, its sequence field address |
| 9–11 | First sequence read, wait-loop sequence read, incoming sequence value for the loop exit |
| 12–13 | Return-join Boolean, sequence value retained for validation |

Phase 0 captures the timer and enters the source; 1/2 resume their own headers;
3 returns already complete. A taken backedge returns 0, completion stores the
result then phase 3 and returns 1, and NULL/invalid phase returns 2. Pending
never publishes a result. Completed and invalid re-entry preserve the entire
record and input image. Sixteen finite ordinary calls group steps without
limiting the source's total retries.

## What it teaches

A wait retry and a failed-validation retry need different destinations and
saved pointer state. In four migration schedules the selected old base still
runs the timer, so the scheduled source returns true. A fresh call on the final
state selects the new inactive base and returns false. Thus restarting on
every entry is observably wrong for this fixture. Keep source read ordering
and early positive exits. Live object lifetime, sequence ordering under real
concurrency and the compiled re-entry runtime remain separate obligations.

The first compiled attempt stopped in the diagnostic read adapter; no timer
entry executed. The repair uses constant addresses for the six real fields.
It changes neither the source loop nor the cut. The completed native object,
controller and image were unchanged and its evidence was reused.

[Analysis](analysis.md), [measurements](measurements.csv), [native schedules](native.csv),
[comparisons](cases.csv), [permanent odd controls](permanent-odd.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-hrtimer-jit-20261013-preflight/`,
`results/proto-hrtimer-active-jit-20261013-01/` and `-02/`.

```sh
python3 experiments/proto/archive/native-abi/hrtimer-active-jit/run.py --out results/<fresh-run>
python3 experiments/proto/archive/native-abi/hrtimer-active-jit/extract.py --raw results/<completed-run> --failed results/<first-attempt>
```
