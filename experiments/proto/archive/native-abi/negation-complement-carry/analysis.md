# Negation by complement/addition changes carry consumers

**Question.** Can a compiler replace register NEG with NOT followed by
ADD 1 when the negated integer and a following carry consumer are observable?

**Setup.** A native module compares the two sequences at 8/16/32/64 bits.
Each starts from the same complete register and arithmetic flag seed,
`0x895` or `0x40`. Eight low-width inputs cover zero, one, 15, 16, the
largest positive signed value, the sign bit, all ones minus one and all
ones. Narrow inputs retain a nonzero upper-register pattern. Immediately
after the operation, PUSHF/POP capture its flags and an actual `ADCQ $0`
updates a distinct receiver initially equal to `0x1234567800000042`.
PUSHF/POP preserve the carry passed to ADC. Disassembly retains all four
NEG forms, four NOT/ADD forms and eight full-width ADC consumers.

Every input runs on CPU 1 in a preemption-disabled task and from a pinned
500-microsecond hard timer. Native C predicts values, six arithmetic flags,
receiver results and context. Independent Python computes subtraction
`0-x` and addition `(~x)+1` with unbounded arithmetic, separately deriving
carry, auxiliary carry, overflow, parity, sign and zero. Three short records
per input avoid the measured printk record limit.

GCC 13.3.0 builds against frozen `b809cfaaf37b` headers. The existing image
is read in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC with GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2
runs real KVM with `-cpu host`, four vCPUs and 512 MiB. The guest reports
AuthenticAMD, AMD EPYC 7R12 and SAHF. This measures native operations;
no LLVM replacement, BPF compilation, verifier admission or BPF JIT ran.

**Result.** One guest completes 128 comparisons, 256 executed sequences
and 256 ADC consumers, including 64 actual hard timers. All expected-value,
six-flag, receiver, context and timeout checks pass.

| Observation | Measured comparisons |
|---|---:|
| Equal complete negated registers | 128 of 128 |
| Opposite carry flags (CF) | 128 of 128 |
| Opposite auxiliary-carry flags (AF) | 128 of 128 |
| Equal overflow, sign, zero and parity flags | 128 of 128 |
| Different following ADC receiver results | 128 of 128 |

For each of the 16 zero-input comparisons, NEG leaves CF clear and the
expansion sets it; the expansion's receiver is one larger. The other 112
comparisons give the reverse. AF is set by NEG when the original low
nibble is nonzero, and by the expansion when that nibble is zero. The
six-flag XOR is always `0x11`. Both sequences set OF in all 16 sign-bit
input comparisons. All 64 writes at 32 bits zero-extend; all 128 writes
at 8/16 bits retain the original upper register bits.

Task preempt count is 1. Timer counts are 65,537 (34 inputs) or 65,538
(30); every timer has `in_hardirq()`=65,536 and IRQs disabled. CPU 1,
page-fault count zero and before/after context agree throughout. Task
elapsed medians are 40 ns for NEG and 30 ns for NOT/ADD; timer medians
are 40 ns for both. These include clocks, dispatch, flag seeding/capture,
ADC and stores, not instruction cycles or a native/BPF comparison. The
maximum is 220 ns. Timer-wait median is 528,045 ns (520,390–568,680),
including the programmed 500,000 ns.

There are no successful-build warnings, guest BUG/WARNING, watchdog
notices, timeouts or missing records. All 386 raw semantic records match
the joined CSV; maximum message length is 483 characters. The original
archive passes its gzip checksum. Independent analysis recomputes every
operation's full value, all six flags and each following receiver result.

**What it teaches.** Integer equality alone cannot justify this rewrite
when flags reach subsequent compiled code. The native NEG carry rule is
consistent with the documented [NEG contract](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=163).
A replacement needs NEG's subtraction flags, including AF, or evidence
that those flags are unused. Memory operands, LOCK forms, other processors
and compiled replacements remain unmeasured.

**Evidence.** This README analyzes both retained runs:
`results/px3-negation-complement-carry-20261010-01/` is a host build diagnostic:
my source edit retained an obsolete macro body and GCC rejected it before
KVM. Its CSV contains 18 compiler notices and one build error; compressed
original source, runner, build inputs/log and audit remain available.
`results/px3-negation-complement-carry-20261010-02/` contains the completed
KVM execution. Initial CSV extraction omitted four literal setup fields
from its schema and failed after the guest passed. The corrected runner
re-extracted the original archive without another guest. Its original
runner and exact extraction notice are compressed, and the notice is in
the CSV. Module/disassembly, console/archive, commands, configuration,
compiler facts and independent audit are retained as compressed raw.

[Adjacent CSV](measurements.csv): 152 data rows, 48,254 bytes, covering both
runs. [Lesson](../../../../../archive/lessons/negation-expansion-complements-carry-flags.md).
Canonical IR, BTF and images were neither copied nor changed. No whole-image
batch ran.

```sh
python3 experiments/proto/archive/native-abi/negation-complement-carry/run.py --out results/px3-negation-complement-carry-<new-run>
python3 experiments/proto/archive/native-abi/negation-complement-carry/analyze.py --out results/px3-negation-complement-carry-<new-run>
```
