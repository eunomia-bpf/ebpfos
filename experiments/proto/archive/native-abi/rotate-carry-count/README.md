# Rotate-through-carry count reduction

**Question.** Can RCL/RCR use one count-reduction rule at every width, and
does zero movement of the value/carry imply an unchanged complete state?

**Setup.** A native module executes CL-count RCL/RCR at 8, 16, 32 and
64 bits. Ten count slots contain 0, 1, width, width+1, width+2, 32, 33,
64, 65 and 255; repeated values at wide sizes deliberately remain separate
slots. Low inputs are zero, one and top-bit|3. Two trials seed arithmetic
flags `0x895` (including CF=1/OF=1) or `0x40` (CF=0/OF=0). ADD on AL seeds
OF; SAHF supplies CF/SF/ZF/AF/PF, then PUSH/POP captures flags around the
single rotate. The full destination begins with retained bits from
`0xdecafbad12340000` above the operand. Disassembly retains all eight forms.

The worker is bound to CPU 1 before startup. Each combination runs in a
preemption-disabled task with IRQs enabled and from a pinned 500-microsecond
hard timer with IRQs disabled. The oracle iterates value/carry steps, checks
unchanged SF/ZF/AF/PF and checks OF only when the masked count is zero or one.
Other OF observations are recorded without requiring a value. Zero-step
32-bit upper-register clearing is classified rather than assumed by the
verdict; 8/16-bit forms must preserve the untouched destination bits.

GCC 13.3.0 builds against frozen `b809cfaaf37b` headers. The existing image
is read in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC with GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2
uses real KVM, `-cpu host`, four vCPUs and 512 MiB; the guest reports
AuthenticAMD, AMD EPYC 7R12 and SAHF support. This is native execution;
no BPF compilation, verifier admission or BPF JIT was exercised.

**Result.** All 960 cases / 480 actual hard timers complete with zero
value, defined-flag or context errors and no timeouts. Masking precedes
carry-ring reduction; a generic raw count modulo (width+1) would disagree.

| Operand width | Masked count | Value/carry steps | Raw width+1 | Raw width+2 |
|---|---|---|---:|---:|
| 8 | CL & 31 | Masked count modulo 9 | 9 → 0 steps | 10 → 1 step |
| 16 | CL & 31 | Masked count modulo 17 | 17 → 0 steps | 18 → 1 step |
| 32 | CL & 31 | Masked count | 33 → 1 step | 34 → 2 steps |
| 64 | CL & 63 | Masked count | 65 → 1 step | 66 → 2 steps |

Carry participates in the result. With a zero low input and count one,
RCL inserts initial CF into bit zero; RCR inserts it into the sign bit.
The resulting CF is the bit rotated out. Both initial CF values match
the oracle. All 312 masked-one cases match the defined OF formula.
The 48 byte/word width+2 cases also move one bit; their value and other
flags match the corresponding count-one cases, including observed OF,
but their masked count exceeds one and the oracle leaves OF unconstrained.

There are 360 zero-step cases. All 312 with masked count zero preserve
all six arithmetic flags. All 48 with masked count 9/17 preserve the
complete destination and CF/SF/ZF/AF/PF, but **20 change OF** (8 RCL,
12 RCR). For example, RCL8 of full input `0xdecafbad12340083`, CF=1/OF=1,
by count 9 retains that full input and CF=1 but clears OF: arithmetic flags
change `0x895 → 0x95`. The masked-count condition excludes OF from this
case's verdict. This is an observation, not a promised OF result.

Among all zero-step cases, every 32-bit form clears the upper half (96
cases), while byte/word/64-bit forms retain the full destination (264).
Nonzero byte/word forms also preserve every untouched high bit; 32-bit
forms zero-extend their result. These are register controls, with no memory
operand accesses or fault handling.

All operations stay on CPU 1 with explicit page-fault count zero and
matching before/after context. Task preempt count is 1; timer counts are
65,537 (280 calls), 65,538 (199), and 65,793 (one). The last includes an
additional `0x100` count field; its entry path was not traced. Every timer
has `in_hardirq()`=65,536 and IRQs disabled. No fixed total preempt-count
assumption is needed to check context restoration.

Elapsed medians are 40 ns for both instructions in both contexts, including
clock reads and flag seeding/capture, not instruction cycles. The 250 ns
maximum remains in the CSV. Timer-wait median is 527,635 ns
(511,790–578,320), including the programmed 500,000 ns. The original complete
archive passes its gzip checksum. There are no build warnings, guest
BUG/WARNING, watchdog notices or extraction errors. Independent Python
analysis rotates a width+1-bit integer, rather than iterating the guest's
bit-step formula, to recompute all values/carries and defined flags; it
checks coverage/context and matches all 962 raw semantic records to the CSV.

**What it teaches.** A carry rotate needs the incoming carry, the masked
count, the value/carry step count and destination width. A zero step count
does not establish an unchanged full register or a defined retained OF.
The [Intel rotate reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=525)
(pp. 4-523–525) gives the count reductions and predicates OF on the masked
count, which these controls preserve. Its description's zero-bit wording
must not be used to infer OF preservation from the reduced step count alone.
Immediate, memory, high-byte, ordinary ROL/ROR, other processors and any
compiler replacement or stock verifier bounds remain unmeasured.

**Evidence.** This README analyzes `results/px3-rotate-carry-count-20261010-01/`,
which retains compressed console, complete guest archive, build log,
module/disassembly, frozen headers, config/compiler facts, commands and audit
summary. [Adjacent CSV](measurements.csv): 964 data rows, 207,368 bytes.
[Lesson](../../../../../archive/lessons/carry-rotate-mask-versus-ring-steps.md).
Canonical IR, BTF and images were neither copied nor changed. No whole-image
batch ran.

```sh
python3 experiments/proto/archive/native-abi/rotate-carry-count/run.py \
  --out results/px3-rotate-carry-count-<new-run>
```
