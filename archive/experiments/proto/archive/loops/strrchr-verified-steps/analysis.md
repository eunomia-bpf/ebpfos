# Last-match scan result

Raw: `results/proto-strrchr-verified-steps-20261012-01/`.
Both separate KVM controllers return zero. Frozen C++ dependencies, selected
IR, objects, disassembly, stack sizes, complete native/JIT read streams,
verifier logs, guest commands and serial output are compressed there.
LLVM/Clang 18.1.3, BPF v3, QEMU 8.2.2, KVM/four CPUs/1 GiB. Both guests
run Linux 7.1.8 `b809cfaaf37b-dirty` #63, GCC 13.3.0, built October 3;
commands retain the actual image hash. This is the diagnostic image's stock
verifier, distinct from WK's current L1 context. Native execution runs the
extracted Linux leaf in userspace in its separate Linux guest, not kernel
string callers.

The fixed [priority CSV](../integer-parser-verified-steps/priority.csv) ranks
`strrchr` eleventh: WK `175901`, load ID 20730, loop-bound failure,
12,266 overlapping compiled callers. Other blockers remain in those closures;
this is not an isolated admission-gain prediction. Earlier string prototypes
measured comparison results. This scan must retain and eventually return an
earlier pointer while continuing to read; that root was unmeasured.

Both native and BPF start with the same named extraction from
`.build/wk-whole-kernel/20261011T235356Z/prepared/linked.bc`.
There are no real callees or assembly instructions to lower. Native
construction exposes the original body under a separate name. A second clone
observes its one byte-load site after clearing inherited effect attributes.
BPF replaces that site with a diagnostic nofault reader. Unsplit and cut
forms share the reader; this selected recipe is not a compiler-wide comparison
with WK's pipeline.

The source reduces its `int` argument to a character byte, scans forward,
updates `last` on a match, and stops after reading the first NUL. The original
PHIs carry the cursor and candidate; the select, byte comparison, increment
and exit remain. Matching zero updates the candidate to the terminator
before exit. The reused C++ cut redirects the actual self-loop backedge to
pending and resumes at that header. Six adapter slots and eight conservative
spills use fourteen eight-byte slots: 112 bytes. The primitive has no loop;
the group makes sixteen finite calls and stops on completion. No source
length guard, count mask or verifier budget change is introduced. Step,
group and entry use zero stack bytes; the reader uses eight.

| Calls per entry | Loaded BPF slots / JIT bytes | Processed / states | Pending returns | Test-run calls | Byte reads |
|---:|---:|---:|---:|---:|---:|
| 1 | 93 / 493 | 111 / 8 | 196,429 | 199,585 | 197,481 |
| 16 | 156 / 778 | 174 / 16 | 11,888 | 15,044 | 197,481 |

Unsplit returns -EINVAL: `infinite loop detected at insn 30`,
142 processed instructions, nine states. Failed-load size fields are zero
because translated/JIT sizes are unavailable; construction uses a 48-byte
unsplit record. Both accepted logs independently verify `strrchr_step`;
the sixteen-call log also verifies `parser_group_16`. Every processed-instruction
limit is 1,000,000. Work totals include entry and diagnostic reads.

All 1,052 uninstrumented native results agree with an independent byte-scan
model, and the observation clone agrees with both. Results are normalized to
an offset in their own input allocation; -1 distinguishes NULL from offset
zero. There are 73 NULL and 979 non-NULL native results. Every JIT completion
matches the exact native offset and every read's offset/value. Binary raw
streams retain every event; the extractor compares both complete JIT streams
byte-for-byte with native. The input stays unchanged, completed/invalid phases
behave as expected, and every error column is zero. A sentinel checks that
the result cell stays untouched during all 208,317 pending returns.
Total: 2,104 completions, 394,962 reads and 214,629 test-run calls, including
the completed/invalid-phase checks.

Inputs span 0–8,191 stored bytes, unique first/middle/last matches, repeated
matches, misses, each byte value, embedded terminators and random strings.
Negative arguments, values above 255 and INT_MIN/INT_MAX exercise the source
conversion. Two 8,191-byte early-match cases return offset zero after all
8,192 reads, retaining the candidate through the full scan. Searches for
zero and 256 return the first NUL, including embedded NULs; later stored bytes
are unchanged and unread. The longest trace has 8,192 reads. Finite comparisons
do not prove all-input equivalence or an arbitrary live object contract.

The 64-event diagnostic buffer is drained between entries. Its bound protects
observation storage without limiting source progress. No overflow or nofault
read fails. Encoded addresses and integer result cells leave original pointer
type, extent, lifetime, fault behavior and typed result transport open.
Concurrent mutation, execution-context retention and a compiled re-entry
runtime are untested; userspace test-run calls resume here. There is no timing,
product change or whole-image admission result. One executed attempt succeeds;
the shared helper's renamed unused entry emits its existing host return-value
warning. Expanded work may be removed only after this analysis and the CSVs
are pushed and the compressed archive checked.

The next unmeasured ranked root is `ktime_get_coarse_real_ts64_mg`.
Rank twelve, `hrtimer_bases_first`, already has admission and execution
measurements in [core-mask-unfold](../../../../../../experiments/proto/archive/loops/core-mask-unfold/README.md), so that
source-bound question is skipped.
