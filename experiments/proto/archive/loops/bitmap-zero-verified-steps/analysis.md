# Zero-bit search result

Raw evidence is `results/proto-bitmap-zero-verified-steps-20261012-01/`.
Both separate KVM controllers return zero. Frozen sources, selected IR,
compiler plugins, objects, disassembly, stack sizes, native observations,
verifier logs, guest commands and serial output are compressed there.
LLVM/Clang 18.1.3, BPF v3, QEMU 8.2.2, KVM with four CPUs and 1 GiB.
Both guests run Linux 7.1.8 `b809cfaaf37b-dirty` #63, GCC 13.3.0,
built October 3. The command records include the actual image hash.
This is the diagnostic image's stock verifier, distinct from WK's current
L1 context. Native execution runs the extracted Linux leaf in userspace
inside its own Linux guest, separately from all BPF execution.

The fixed [priority table](../integer-parser-verified-steps/priority.csv)
ranks `_find_next_zero_bit` eighth: WK `175901`, load ID 15244, loop-bound
rejection, 12,268 overlapping compiled callers. These callers have other
blockers; this count predicts no isolated admission gain. The earlier
[set-bit search](../bitmap-search-verified-steps/README.md) already measured
the generic cut on `_find_next_bit`. This follow-up applies it to the next
actual rejected root rather than repeating a synthetic bitmap question.

Both native and BPF bodies begin with the same named extraction from
`.build/wk-whole-kernel/20261011T235356Z/prepared/linked.bc`.
The native original retains its source loads and TZCNT assembly.
For BPF, the frozen WK assembly plugin decodes that instruction through LLVM
MC (`P_X86_LOWER changed=1 unmapped=0`); the existing zero-count plugin
expands its one intrinsic into scalar integer operations. No new assembly
spelling matcher is introduced. Both unsplit and cut controls share this
lowering and the same diagnostic word reader. This selected recipe omits
WK's other passes, so its instruction numbers and verifier work are not a
compiler-wide comparison with WK's recorded rejection at instruction 42.

The source exits without reading when `start >= nbits`. Otherwise it
complements the first word and masks bits before `start`. Its loop advances
one word and skips all-ones words until a zero bit exists or the source
extent ends. The bit scan and final minimum with `nbits` remain unchanged.
The reused C++ cut redirects the actual backedge to a pending return and
resumes at its original header. Six adapter slots and seventeen conservative
SSA spills occupy 23 eight-byte slots, or 184 bytes. The primitive contains
no loop. The sixteen-call group invokes it a finite number of times and
stops on completion. Neither a source length cap nor a verifier budget change
is used. Step, group and entry frames use zero stack bytes; the diagnostic
reader uses eight.

| Calls per entry | Loaded BPF slots / JIT bytes | Processed / states | Pending returns | Test-run calls | Word reads |
|---:|---:|---:|---:|---:|---:|
| 1 | 184 / 924 | 292 / 24 | 35,835 | 39,519 | 36,942 |
| 16 | 247 / 1,209 | 355 / 32 | 2,107 | 5,791 | 36,942 |

The unsplit load returns -EINVAL: `infinite loop detected at insn 35`,
191 processed instructions, 17 states. Failed-load size fields in the CSV
are zero because translated and JIT sizes are unavailable. Both accepted
logs name an independently safe `bitmap_zero_step`; the sixteen-call log
also names `parser_group_16`. Each processed-instruction limit is 1,000,000.
Work totals include the entry and diagnostic reader as well as source steps.

All 1,228 uninstrumented native results match an independent bit-by-bit
model. A second native clone records the original word reads and agrees
with both. All 2,456 JIT completions match those results and ordered indices.
The fixture checks input preservation, read failures, completed and invalid
phases, and test-run errors; every error column is zero. The 45,310 test-run
calls include completed/invalid-phase checks after each source completion.
Inputs cover 0–65,536 bits, first-word masks, partial tails, full/empty maps,
a single cleared bit at the end or outside the extent, each of the first
128 bit positions, unrestricted starts and deterministic random maps.
Counts of 2^32, 2^63 and UINT64_MAX use a mapped first-word answer or a
no-read exit; no huge bitmap is allocated. The longest scan reads 1,024
words. Finite comparisons do not prove all-input equivalence.

The adapter carries encoded bitmap addresses and replaces the two source
load sites with nofault kernel reads that log word indices. No diagnostic
read fails on the valid mapped fixtures. Trace-buffer bounds protect only
diagnostic storage and do not truncate source progress. Original pointer
type, extent, lifetime and fault behavior remain product obligations.
Concurrent writers, CPU/IRQ context retention and a compiled re-entry
runtime are unmeasured; userspace test-run calls supply resumption here.
There is no performance measurement, product change or whole-image gain.

There is one executed attempt. The shared helper's renamed, unused old
entry emits a host return-value warning; construction, code generation and
both guests succeed. `attempts.csv` retains the successful verdicts. The
initial manual selected-source extraction and plugin diagnostic used this
same raw directory; the frozen runner then repeated and logged them before
building the measured forms. Expanded working files may be removed only
after the analysis and CSVs are pushed and their compressed archive checked.
