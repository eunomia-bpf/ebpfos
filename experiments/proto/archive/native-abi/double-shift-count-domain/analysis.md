# Double-shift count domain and the second source

**Question.** Does count masking define every SHLD/SHRD input, and can a
compiler model them as ordinary funnel shifts at the operand width?

**Setup.** A native module executes CL-count SHLD/SHRD at 16, 32 and
64 bits. Ten count slots contain 0, 1, width-1, width, width+1, 31, 32,
63, 64 and 255; duplicate wide counts remain separate slots. Three low
destination/source pairs are zero/all-ones, all-ones/zero and top-bit|3/
`0x5a5a...`. Bits above the operand are initialized from distinct destination
`0xdecafbad12340000` and source `0x123456789abc0000` patterns. Two trials
seed arithmetic flags `0x895` or `0x40`. ADD/SAHF seed the six flags;
PUSH/POP capture them around one instruction, along with both full registers.
Disassembly retains all six distinct-source CL forms.

The worker is bound to CPU 1 before startup. Each combination runs in a
preemption-disabled task with IRQs enabled and in a pinned 500-microsecond
hard timer with IRQs disabled. The oracle distinguishes the masked count
from its defined domain. Defined nonzero cases check destination and
CF/SF/ZF/PF, plus OF for count one; AF and multi-bit OF remain unasserted.
Zero count checks preserved arithmetic flags. Counts exceeding the operand
width record destination/flags without an oracle: `value_defined=0`,
`flag_mask=0`, and unused zero `expected_*` placeholders. Every call checks
unchanged full source and context. Zero-count 32-bit upper clearing is
classified rather than assumed by the verdict.

GCC 13.3.0 builds against frozen `b809cfaaf37b` headers. The existing image
is read in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC with GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2
uses real KVM, `-cpu host`, four vCPUs and 512 MiB; the guest reports
AuthenticAMD, AMD EPYC 7R12 and SAHF support. This is native execution;
no LLVM replacement, BPF compilation, verifier admission or BPF JIT ran.

**Result.** Run 01 stops during host Kbuild with three
`-Werror=misleading-indentation` errors: each multiline if/else had its switch
break on the else line. No guest ran. Run 02 separates those statements and
also fills the zero-count expected-carry metadata from the seeded CF;
the assembly under test is unchanged. The initial source and diagnostics
remain compressed in run 01, and all four failure rows remain in the CSV.

Run 02 completes 720 calls / 360 actual hard timers. All 624 defined-count
cases match their destination and defined flags; all 720 full source/context
checks pass with no timeouts. The other 96 calls deliberately exercise
architecturally undefined 16-bit counts and provide observations only.

| Width | Count mask | Defined masked counts | Masked count equal to width |
|---|---|---|---|
| 16 | CL & 31 | 0–16 | 16: destination low word becomes source low word |
| 32 | CL & 31 | All possible 0–31 | Raw 32 masks to zero |
| 64 | CL & 63 | All possible 0–63 | Raw 64 masks to zero |

All 24 count-16 word shifts copy the source low word and preserve the
destination's higher bits. SHLD's CF is the old destination bit 0; SHRD's
CF is its old bit 15. The full source remains unchanged, including the
unused upper bits. All other defined nonzero results use bits from both
operands; all 120 masked-one cases also match defined OF.

All 240 zero-count calls preserve the six arithmetic flags. Every zero-count
32-bit form clears the upper half (96 cases); word/64-bit forms retain the
full destination (144). The 96 undefined observations have masked count
17 or 31 at width 16. For example, destination `0xdecafbad12348003` and
source low word `0x5a5a` yield SHLD17 low word `0xb4b4`, SHLD31 `0x2d2d`,
SHRD17 `0x2d2d`, and SHRD31 `0xb4b4` on this host. These samples establish
no required destination, flag value or verifier range for those counts.

All calls stay on CPU 1 with explicit page-fault count zero and matching
before/after context. Task preempt count is 1; timer counts are 65,537
(175 calls), 65,538 (184), and 65,793 (one, with an additional `0x100`
field whose origin was not traced). Every timer has `in_hardirq()`=65,536
and IRQs disabled. Elapsed medians are nanoseconds including clock reads
and flag seed/capture, not instruction cycles or a native/BPF comparison.

| Context | SHLD | SHRD |
|---|---:|---:|
| Task | 40 | 40 |
| Hard timer | 45 | 50 |

The 260 ns maximum remains in the CSV. Timer-wait median is 528,475 ns
(513,280–583,770), including the programmed 500,000 ns. Run 02 has no build
warnings, guest BUG/WARNING, watchdog notices or extraction errors; its
original complete archive passes the gzip checksum. Independent Python
analysis shifts a concatenated pair of words to reproduce all 624 defined
results and flags, checks source/context and coverage for all 720 calls,
and matches all 722 raw semantic records field-for-field. Undefined outputs
are recorded without a value assertion; run 01's host errors are also checked.

**What it teaches.** The 16-bit form needs a domain beyond count masking
and a defined whole-word transfer at count 16. The
[Intel SHLD/SHRD reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=613)
(pp. 4-611–615) describes these cases. Inference from the documented
[LLVM funnel-shift semantics](https://llvm.org/docs/LangRef.html#llvm-fshl-intrinsic):
an unqualified i16 funnel shift reduces 16 modulo 16 and returns the original
destination, disagreeing with all 24 native source-word transfers here.
That comparison is a semantic inference, not an executed LLVM lowering.
Zero/count-width handling, source preservation, full-register writeback
and defined flags remain separate compiler obligations. Immediate, memory,
aliased-register forms, other processors and compiled replacements remain
unmeasured.

**Evidence.** This README analyzes both
`results/px3-double-shift-count-domain-20261010-01/` (failed host build) and
`results/px3-double-shift-count-domain-20261010-02/` (real KVM execution).
Raw retains compressed build inputs/logs, initial failed source, and the
successful module/disassembly, console, complete guest archive, commands,
config/compiler facts and audit summaries. [Adjacent CSV](measurements.csv):
728 data rows, 190,721 bytes, covering both runs.
[Domain lesson](../../../../../archive/lessons/double-shift-width-and-defined-count.md);
[build lesson](../../../../../archive/lessons/kbuild-misleading-switch-break.md).
Canonical IR, BTF and images were neither copied nor changed. No whole-image
batch ran.

```sh
python3 experiments/proto/archive/native-abi/double-shift-count-domain/run.py \
  --out results/px3-double-shift-count-domain-<new-run>
```
