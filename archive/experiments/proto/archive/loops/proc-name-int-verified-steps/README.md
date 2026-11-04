# Proc-name conversion with exact length and overflow exits

## Question

Can the unchanged generic loop cut admit `name_to_int`, preserving the
supplied name length, leading-zero rejection, strict decimal-prefix limit
and unsigned invalid result across suspension?
The preceding mount-count prototype listed this question. WK's completed
`163930Z` ranking records its jump-limit rejection on **846 of 1,012 BusyBox
paths**; [priority.csv](priority.csv) retains the selection. Earlier parser
prototypes do not measure this function's length and conservative cutoff.

## Setup

Extract the original [Linux function](../../../../../../kernel/fs/proc/util.c) from
canonical LLVM 18.1.3 IR in place. It has one loop and no helper or assembly
body to replace. The 16-byte `qstr` contains the length at byte 4 and name
pointer at byte 8. Linux rejects a leading zero when signed length exceeds
one. Each loop reads a byte, rejects non-digits or an accumulated prefix
at least 429,496,728, then multiplies/adds and decrements the signed length.
An invalid name returns `UINT_MAX`, not an overflow flag or parsed prefix.

C++ emits the unsplit control, one step and sixteen ordinary step calls
using the unchanged [generic cut](../integer-parser-verified-steps/shape.cpp).
Separate four-vCPU, 1-GiB KVM guests run the original native function and
the eBPF JIT. Checked private readers record source byte/length/pointer loads.
An independent model ranks significant decimal prefixes as strings and uses
the canonical IR's wrapping 32-bit count. The original, observation clone and
model must agree; every suspended trace prefix and complete source image
must agree with the compiled form. Completed/invalid re-entry must preserve
the whole diagnostic record.

The 3,026 requests cover all 256 byte values at eleven positions, values around
the prefix cutoff, supplied lengths shorter/longer than the text, leading
zeros, embedded NULs and strings through 4,096 bytes. Zero/high-bit length
metadata are separate compiler-width diagnostics, not valid BusyBox pathname
contracts. The `INT_MIN` length case supplies 4,095 zeros followed by `x`.
It bypasses the leading-zero check and its first decrement wraps positive
in the original IR, so all 4,096 bytes are read. No artificial digit cap is added.

Actual verifier image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42; SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM/BPF target: 18.1.3, `v3`. This existing dirty image is distinct from
WK's current L1 image and pristine upstream Linux. Its verifier/JIT and
budgets are unchanged. No new KOperation or native registration is needed.

## Result

| Form | Complete load | BPF slots | JIT bytes | Verifier work / states | Record bytes |
|---|---|---:|---:|---:|---:|
| Original loop | E2BIG: 8,193 jumps | unmeasured | unrun | 69,716 / 828 | 48 |
| One step | accepted | 161 | 844 | 230 / 16 | 152 |
| Sixteen calls | accepted | 224 | 1,129 | 293 / 24 | 152 |

The 1,000,000-instruction limit stays unchanged. Complete logs independently
verify the step and group. All **6,052** compiled comparisons pass:
**63,112 ordered reads**, unchanged source bytes and exact 32-bit answers,
zero errors. Native coverage has 19 leading-zero rejections, 2,746 non-digit
rejections, 164 prefix-limit rejections and 97 accepted names. The largest
accepted value is 4,294,967,279.

| Provided text / length | Native and compiled answer |
|---|---|
| `4294967279`, 10 | 4,294,967,279 |
| `4294967280`, 10 | invalid, although the number fits in 32 bits |
| `123x`, 3 | 123; the suffix is unread |
| `123x`, 4 | invalid |
| `123`, 0 | 1 in the separate zero-length diagnostic |
| 4,095 zeros then `x`, raw length `0x80000000` | invalid after 4,096 loop reads |

All 19,792 pending prefixes pass. Single-step execution takes 19,537 source
backedges; grouping takes 255 pending entries, all in the wrapped-length case.
Every case's single-step edge count equals the native/model count. Pending
returns retain the result sentinel; terminal and invalid entries make no read
or record change.

## Compiler shape for U

The [shared exact shape](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u)
is unchanged. The taken edge from `name_to_int.bb.4` to header
`name_to_int.bb.3` stores the advanced byte pointer, decremented 32-bit length
and updated accumulator before returning pending. Phase 1 resumes that header;
it does not reread the `qstr` or repeat the pre-loop leading-zero test. Source
reads in the header execute anew. Phase 0 runs the source entry; phase 2 is
complete. Cell 4 is the phase, cell 5 the result; 13 conservative spills and
six base cells use 152 bytes. No state encoding is refined.

Length and accumulator both occupy 32-bit source values, but their comparisons
have different signedness. Narrowing saved values back to that width preserves
the signed counter wrap and unsigned prefix test. The wrapper zero-extends the
source return: invalid is `0x00000000ffffffff`, not a sign-extended 64-bit `-1`.
Sixteen-call grouping limits work per entry and supplies no completion bound.

## What it teaches

A conventional integer parser would accept some values this Linux function
rejects. A NUL-terminated parser would also read a different prefix. Preserve
the exact cutoff, byte order, supplied length and result width. The long zero
diagnostic disproves an unconditional eleven-byte bound for the emitted
function; a shorter bound needs an established signed-length input fact.
The unchanged loop cut preserves the measured behavior without that assumption.

Live typed names, pointer lifetime and compiled re-entry remain open. This
private experiment adds no product rule, new KOperation, native-set entry,
whole-image batch or WK gain. Matching-image native-set ranking remains pending.
Next distinct BusyBox candidate: `set_dumpable`'s retry and preservation of
the surrounding flag bits, subject to WK re-ranking and existing measurements.

[Analysis](analysis.md), [measurements](measurements.csv),
[boundaries](boundaries.csv), [coverage](coverage.csv), [native](native.csv),
[comparisons](cases.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-proc-name-int-20261012-01/` (execution) and
`-02/` (same-object named loads only).

```sh
python3 experiments/proto/archive/loops/proc-name-int-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/proc-name-int-verified-steps/retry.py --raw results/<fresh-run> --out results/<fresh-named-run>
python3 experiments/proto/archive/loops/proc-name-int-verified-steps/extract.py --raw results/<fresh-run> --retry results/<fresh-named-run>
```
