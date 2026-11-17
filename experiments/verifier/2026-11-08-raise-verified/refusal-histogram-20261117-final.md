# Census 917, every row classified from its full verifier log

31,693 load rows, all 17 batches. Source: `guests/batch-*/run-output.tar.gz`
-> `objects/loads.csv`, whose `rejection` column holds each load's whole
verifier log. The classification takes the last reason line in the log, not
the 106-character `first_diagnostic` of `entries.csv`; the two disagree for
5,000+ rows.

| Bytes | Share | Refusal | Tree fix | Needs |
|---:|---:|---|---|---|
| 19,767 | 62.4% | *(verified)* | - | - |
| 2,649 | 8.4% | `invalid mem access '<type>'` | 2, 4, 6 | partly fixed |
| 1,818 | 5.7% | `invalid variable/negative offset` | none | **new: trusted pointer, word offset** |
| 1,120 | 3.5% | `unbounded min value` (pointer math) | 4, 7 | partly fixed |
| 1,045 | 3.3% | `load CPU budget exceeded` | none | queue setting |
| 1,006 | 3.2% | `R<n> type=... expected=...` | 5, 7 | fixed in tree |
| 868 | 2.7% | `min value is outside of the allowed memory range` | none | **new: bounds deduction** |
| 595 | 1.9% | `load worker ended (signal 9)` | none | **guest RAM** |
| 390 | 1.2% | `cannot use helper bpf_unspec#0` | none | lowering (`ALTERNATIVE`) |
| 264 | 0.8% | `same insn cannot be used with different pointers` | 8 | diagnostic only |
| 217 | 0.7% | `recursive call from f() to f()` | none | **new: recursion** |
| 215 | 0.7% | `invalid func unknown#<id>` | none | lowering (call target) |
| 193 | 0.6% | `sleepable global function ... in non-sleepable prog` | none | **new: prog type** |
| 117 | 0.4% | `unbounded memory access` (native call arg) | none | native call contract |
| 111 | 0.4% | `The sequence of 1048577 jumps is too complex` | **this turn** | `1<<22` |
| 109 | 0.3% | `64-bit pointer arithmetic prohibited` | none | **new: pointer as int** |
| 95 | 0.3% | *(log empty, `-95` EOPNOTSUPP)* | none | needs a log |
| 75 | 0.2% | `must be referenced or trusted` | none | ref tracking |

## What this replaces

`census-917-final-20261117.md` and `unbounded-min-20261117.md` counted from
`entries.csv`'s first line, which truncates a log at its first 106 characters.
The 740 and 337 figures there were prefix artifacts. `option-a-cohort-20261117.md`
has the fix-2 cohort measured the same way as here: 663.

## The four families nothing addresses yet

1. **1,818 invalid variable/negative offset.** A trusted BTF pointer written
   through an offset the source derived from a word (`blk_queue_flag_clear`:
   `R3 is ptr_request_queue invalid variable offset: off=0,
   var_off=(0x0; 0x3ffffff8)`). `check_ptr_to_btf_access` requires a constant
   offset (verifier.c:9285). The offset is masked to the field's own bit width,
   so a bounded-width mask is the argument, not a full range.
2. **868 min outside memory range.** The source's own bound check did not
   become a `smin`; the deduction, not a relaxation, is missing.
3. **217 recursive call.** The compiled function calls itself, which the
   verifier forbids outright; needs either inlining or a call-depth allowance.
4. **215 invalid func unknown.** Same lowering gap as the 390 `unspec` rows:
   an `asm goto` block's call has no BTF target.
