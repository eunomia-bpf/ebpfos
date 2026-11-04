# Clocksource flags after sequence validation

**Question.** Can the existing loop split admit `timekeeping_valid_for_hres`,
retaining clocksource changes and returning its integer flag only after a
successful sequence validation? Completed WK `20261013T025513Z` selects its
loop rejection on 843 overlapping BusyBox paths. Existing prototype READMEs
contain no measurement of this function.

**Setup.** Extract one function from canonical LLVM 18.1.3 IR in place. Use
the existing PAUSE/barrier lowering and unchanged C++
[loop split](../integer-parser-verified-steps/shape.cpp). Separate four-vCPU,
1-GiB KVM guests run native source and BPF v3 forms. Original native calls
check initial/final stable snapshots; a native observation clone compares
scripted reads against compiled execution. The scripts exercise 0/1/17/65
odd reads, 0/1/7 failed validations, sequence wrap, and clocksource changes
with different full 64-bit flags. These are controlled reader schedules.

**Result.** The uncut form rejects at instruction 10 after 44 processed
instructions. Both split forms and the sixteen-call group verify independently
with the processed-instruction limit unchanged at 1,000,000:

| Calls per entry | Processed instructions | Record bytes | Comparisons | Pending returns |
|---:|---:|---:|---:|---:|
| 1 | 250 | 88 | 120 | 9,120 |
| 16 | 313 | 88 | 120 | 550 |

All **240 separate-native/JIT comparisons** preserve **21,780 ordered reads**,
final input/control images and the exact integer result, zero errors. All
240 original stable calls match an independent flags model. Initial and
final original results differ in 24 schedules; they remain separate.
Permanent-odd controls stay pending through 64 entries, with the result
untouched. [Measurements](measurements.csv), [cases](cases.csv),
[native controls](native.csv), [attempts](attempts.csv).

**What it teaches.** Failed validation must restart the pointer/flag reads;
keeping a previously read clocksource would return the wrong flag when the
source changes. An odd-wait suspension resumes that wait. Pending is neither
failure nor a source result: completion returns exactly `flags & 32` (0 or
32), and an active writer can keep the operation pending indefinitely.

## Exact compiler shape for U

Cut `hres.bb.3 → hres.bb.1` after failed validation (phase 1), and
`hres.bb.2 → hres.bb.2` after another odd sequence read (phase 2). The initial
entry into the odd wait is unchanged. All source reads, barriers and PHI
predecessor stores execute before returning pending; resume dispatches directly
to the respective header. Phase 1 rereads sequence, clocksource and flags.
Phase 2 continues PAUSE/sequence sampling before any clocksource read.

The unchanged representation has eleven full-width cells: 0–3 unused, 4
phase, 5 result, 6 first sequence sample, 7 wait sequence sample, 8 candidate
flags, 9 merged sequence, 10 exit flags. Failed/odd edges return 0 without
writing cell 5. Successful validation reaches the original mask, writes
cell 5, sets phase 3 and returns 1. Complete re-entry changes nothing;
invalid/NULL state returns 2. The sixteen-call form groups finite ordinary
calls. No state encoding is refined and no source retry bound is imposed.

**Evidence and scope.** [Analysis](analysis.md) cites compressed
`results/proto-timekeeping-hres-20261013-preflight/`, `-01/`, and `-02/`.
The first C++ build fails before KVM; the corrected pair completes without
kernel warnings. Guest image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This diagnostic image differs from WK's L1 image; stock verifier/JIT semantics
and limits are unchanged. Checked private field readers leave live pointer
authority, clocksource lifetime, ordering and compiled runtime re-entry open.
No product change, new KOperation, whole-image run or admission gain.

```sh
python3 experiments/proto/archive/loops/timekeeping-hres-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/timekeeping-hres-verified-steps/extract.py --raw results/<fresh-run>
```

Pass `--source <retained-source.bc.gz>` if the preflight has been retired.
Python orchestrates and reports; LLVM transforms and libbpf control are C++.
The analysis also reuses the ranked scheduler/allocator/tree answers and RT's
completed 8/32/128-entry measurement, without repeating those questions.
