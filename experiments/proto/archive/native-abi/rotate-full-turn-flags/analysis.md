# A full ordinary rotate can change carry

**Question.** Does an ordinary ROL/ROR full turn preserve carry when the
value returns to its input, and how does operand width change that answer?

**Setup.** A native module executes CL-count ROL/ROR at 8, 16, 32 and
64 bits. Ten count slots contain 0, 1, width, width+1, width+2, 32, 33,
64, 65 and 255; duplicates at wide sizes remain separate slots. Low inputs
are zero, one and top-bit|3. Two trials seed arithmetic flags `0x895`
(CF=1/OF=1) or `0x40` (CF=0/OF=0). ADD on AL seeds OF; SAHF supplies
CF/SF/ZF/AF/PF, then PUSH/POP captures flags around the single rotate.
The full destination retains bits from `0xdecafbad12340000` above the
operand. Disassembly shows all eight fixed CL-count forms.

Each combination runs in a preemption-disabled task with IRQs enabled and
from a pinned 500-microsecond hard timer with IRQs disabled. The worker is
bound to CPU 1 before startup. The oracle checks masked-count value rotation,
CF selected by the masked count, unchanged SF/ZF/AF/PF, and OF only for
masked counts zero/one. Other OF observations are recorded without requiring
a value. Zero-step 32-bit upper-register clearing is classified rather than
assumed by the verdict; byte/word untouched bits must remain intact.

GCC 13.3.0 builds against frozen `b809cfaaf37b` headers. The existing image
is read in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC with GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2
uses real KVM, `-cpu host`, four vCPUs and 512 MiB. The guest reports
AuthenticAMD, AMD EPYC 7R12 and SAHF support. This is native execution;
no BPF compilation, verifier admission or BPF JIT was exercised.

**Result.** All 960 cases / 480 actual hard timers complete with zero
value, defined-flag or context errors and no timeouts. ROL/ROR mask CL to
five bits (six at width 64), then rotate the value by that count modulo
operand width. Carry uses the masked count before the modulo reduction.

| Operand width | Raw count for one full turn | Masked count | Value steps | Returned CF |
|---|---:|---:|---:|---|
| 8 | 8 | 8 | 0 | ROL: input bit 0; ROR: input bit 7 |
| 16 | 16 | 16 | 0 | ROL: input bit 0; ROR: input bit 15 |
| 32 | 32 | 0 | 0 | Initial CF retained |
| 64 | 64 | 0 | 0 | Initial CF retained |

All 48 byte/word full turns retain the complete destination and match the
defined edge-bit CF; **24 change CF** (12 ROL, 12 ROR). For example,
ROL8 of `0xdecafbad12340001` by count 8 with CF=0 returns the identical
full register but CF=1. The flags observed in that case change `0x40 →
0x841`; its OF=1 is recorded but unconstrained. Across the full-turn controls,
24 observations change OF, with 20 also changing CF. The other four OF-only
changes show why unchanged CF does not establish unchanged complete flags.
None of these multi-bit OF observations is promoted to a defined result.

There are 360 zero-value-step cases: 312 have masked count zero and retain
all six arithmetic flags; 48 are the full turns above, of which only 20
retain all six observed flags. Every zero-step 32-bit form clears the upper
destination half (96 cases); byte/word/64-bit forms retain the entire input
(264). All nonzero byte/word forms preserve untouched high bits, while
32-bit forms zero-extend. All 480 paired values agree across initial CF
choices, and all 324 nonzero-masked-count pairs also agree on returned CF.
Incoming CF participates only in masked-zero flag preservation, unlike RCL/RCR.

All 312 masked-one cases match defined OF. Another 48 narrow width+1 cases
move one bit after reduction but have a larger masked count; the oracle
excludes their OF. SF/ZF/AF/PF stay at their seeded values in every case.
These are register-only controls with no memory operand or fault handling.

Every operation stays on CPU 1 with explicit page-fault count zero and
matching before/after context. Task preempt count is 1; timer counts are
65,537 (268 calls) / 65,538 (212), with `in_hardirq()`=65,536. Elapsed
medians are nanoseconds including clock reads and flag seeding/capture,
not single-instruction cycles or a native/BPF speed comparison.

| Context | ROL | ROR |
|---|---:|---:|
| Task | 30 | 35 |
| Hard timer | 40 | 40 |

The 250 ns maximum remains in the CSV. Timer-wait median is 526,640 ns
(519,240–585,100), including the programmed 500,000 ns. The original
complete archive passes its gzip checksum. There are no build warnings,
guest BUG/WARNING, watchdog notices or extraction errors. Independent
Python analysis permutes bit positions rather than iterating the guest's
one-step formula, checks all values/carries and defined flags, verifies
coverage/context and matches all 962 raw semantic records to the CSV.

**What it teaches.** Replacing a full ordinary rotate with a no-op can lose
defined carry effects; checking only its low value would miss the error.
The [Intel rotate reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=526)
(pp. 4-524–525) tests the masked count for CF/OF separately from the value's
modulo count; this AMD guest agrees. Preserve that distinction and full
register writeback in a compiler lowering. Immediate, memory, high-byte,
other processors and any compiled replacement or stock verifier bounds
remain unmeasured.

**Evidence.** This README analyzes
`results/px3-rotate-full-turn-flags-20261010-01/`, which retains compressed
console, complete guest archive, build log, module/disassembly, frozen
headers, config/compiler facts, commands and audit summary.
[Adjacent CSV](measurements.csv): 964 data rows, 213,462 bytes.
[Lesson](../../../../../archive/lessons/full-turn-rotate-is-not-flag-noop.md).
Canonical IR, BTF and images were neither copied nor changed. No whole-image
batch ran.

```sh
python3 experiments/proto/archive/native-abi/rotate-full-turn-flags/run.py \
  --out results/px3-rotate-full-turn-flags-<new-run>
```
