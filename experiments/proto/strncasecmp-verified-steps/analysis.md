# Case-comparison loop result

Raw evidence: `results/proto-strncasecmp-verified-steps-20261012-01/`.
Both separate KVM controllers return zero. Frozen C++ dependencies, selected
IR, objects, disassembly, stack sizes, full read streams, verifier logs,
guest commands and serial output are compressed there. LLVM/Clang 18.1.3,
BPF v3, QEMU 8.2.2, KVM/four CPUs/1 GiB. Both guests use Linux 7.1.8
`b809cfaaf37b-dirty` #63, GCC 13.3.0, built October 3. Commands retain the
actual image hash. This is the diagnostic image's stock verifier, distinct
from WK's current L1 context. Native execution runs the extracted Linux leaf
in userspace inside a separate native Linux guest, not its kernel callers.

The fixed [priority CSV](../integer-parser-verified-steps/priority.csv) ranks
`strncasecmp` ninth: WK `175901`, load ID 20738, verifier-complexity failure,
12,268 overlapping compiled callers. Those callers have other blockers;
this is not an isolated admission-gain prediction. The earlier
[strcmp cut](../strcmp-verified-steps/README.md) measured an unbounded,
case-sensitive loop. This root has a real length counter, extra equality
branches and classification-table accesses. Its question was unmeasured.

Both native and BPF bodies start with the same named extraction from
`.build/wk-whole-kernel/20261011T235356Z/prepared/linked.bc`, including the
original 256-byte `_ctype` initializer. No assembly or callee lowering is
needed. The original native body retains its loads, branches and returns.
A second clone records reads after clearing
the inherited readonly/effect attributes. BPF retains ordinary reads from
the actual constant table and replaces only the two string-load sites with
diagnostic nofault reads. Unsplit and cut controls share these observations;
this selected recipe is not a compiler-wide comparison with WK's pipeline.

The source checks a zero length before reading. Each iteration reads both
strings, exits on either terminator, skips folding when raw bytes agree,
otherwise reads `_ctype` for both bytes and folds its upper-case bit.
Unequal folded bytes exit; equal bytes continue after decrementing the
source length. The final result is the full unsigned-byte difference,
including the source's unfolded values on a terminator exit. The real table
includes Latin-1 uppercase ranges, so ASCII-only replacement would change
results. Its initializer and all these branches remain.

The reused C++ cut spills cross-block values and PHIs, redirects the actual
backedge to pending, and resumes at its original header. Six adapter slots
and nineteen conservative spills, including observation temporaries, use
25 eight-byte slots: 200 bytes. The primitive has no loop; the group makes
sixteen finite calls and stops on completion. No source count cap, count mask
or verifier budget change is introduced. Step, group, entry and event-writer
frames use zero stack bytes; the diagnostic reader uses eight.

| Calls per entry | Loaded BPF slots / JIT bytes | Processed / states | Pending returns | Test-run calls | String / table reads |
|---:|---:|---:|---:|---:|---:|
| 1 | 197 / 1,068 | 365 / 22 | 120,195 | 127,152 | 243,950 / 209,216 |
| 16 | 260 / 1,353 | 428 / 30 | 7,360 | 14,317 | 243,950 / 209,216 |

Unsplit returns -E2BIG after `The sequence of 8193 jumps is too complex.`:
137,619 processed instructions, 1,395 states. Failed-load size fields are
zero because translated/JIT sizes are unavailable. Both accepted logs name
an independently safe `strncasecmp_step`; the sixteen-call log also names
`parser_group_16`. Each processed-instruction limit remains 1,000,000.
Work totals include entry and observation helpers.

All 2,319 original native results agree with an independent range-based
case-folding model; the observation clone agrees with both. Every JIT result
matches the native full integer result. Binary raw streams retain the read
kind, string offset or table index, and complete byte value for every event.
The extractor compares both complete JIT streams byte-for-byte with the
native stream. The independent model checks read order and table upper-case
bits; complete table-byte comparisons use the actual native observations.
Total: 4,638 completions, 906,332 reads and 141,469 test-run calls, including
completed/invalid-phase checks. Every error column is zero, and inputs remain
unchanged. Inputs reach 8,191 bytes, cover zero/before/at/after mismatch length
boundaries, every byte value, Latin-1 case pairs, embedded NULs and random
strings. UINT64_MAX lengths terminate on a valid mismatch or mapped NUL.
There are 539 zero-length cases and 613 nonzero native results. The longest
trace has 32,766 reads. This finite set is not an all-input proof.

Each entry has a 64-event diagnostic buffer, enough for sixteen source
iterations. The controller drains and clears it between entries; overflow
flags protect observation storage and never truncate source progress.
No overflow or nofault read fails. Userspace test-run calls supply re-entry.
Encoded string addresses leave source pointer type, extent, lifetime and
fault behavior open. Concurrent mutation, CPU/IRQ context retention and a
compiled re-entry runtime are untested. There is no timing, product change
or whole-image admission result. One executed attempt succeeds; the shared
helper's renamed unused entry emits its existing host return-value warning.
Expanded work may be removed only after this analysis and the CSVs are
pushed and the compressed archive checked.
