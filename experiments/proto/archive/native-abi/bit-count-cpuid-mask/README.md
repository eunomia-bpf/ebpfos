# Bit-count instructions under CPUID masking

**Question.** Does hiding BMI1 and ABM in a KVM guest make fixed `TZCNT` and
`LZCNT` encodings execute legacy `BSF` and `BSR` behavior, so that the guest
can test compiler lowering for older processors?

**Setup.** One native Linux module executes register-only BSF, BSR, TZCNT
and LZCNT at 32 and 64 bits. Six inputs cover zero, one, the top bit, 16,
all bits set, and the top bit combined with 16. Eight trials vary the tied
destination, initialized to `0xdecafbad12340000 | trial`. Each instruction
follows STC and captures CF/ZF with SETcc. Fixed assembly bypasses compiler
feature selection and Linux alternatives; the retained disassembly shows
all eight forms, including F3-prefixed BC/BD count encodings.

The worker is bound to CPU 1 before startup. Each input runs in a
preemption-disabled task with IRQs enabled and in a pinned 500-microsecond
hard timer with IRQs disabled. The two boots run sequentially with QEMU
`-enable-kvm -cpu host` and `-enable-kvm -cpu host,-bmi1,-abm` respectively;
both have four vCPUs and 512 MiB. Raw CPUID on the executing CPU and Linux's
boot feature bits are recorded separately. The guest verdict checks
defined scan behavior for BSF/BSR and allows either defined count or scan
behavior for the prefixed instructions; classification answers the question.
Undefined legacy zero destinations and CF are recorded without a required
value or inferred bound.

GCC 13.3.0 builds against frozen `b809cfaaf37b` headers. The existing image
is read in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC with GCC 13.3.0 / GNU ld 2.42. QEMU is 8.2.2;
both guests report AuthenticAMD, AMD EPYC 7R12. This is native execution;
no BPF compilation, verifier admission or BPF JIT was exercised.

**Result.** Both boots complete 768 cases / 384 hard timers with zero
failures, context errors or timeouts. All 768 paired result/flag observations
agree across boots, although all four advertised/kernel feature bits change.

| Per-boot observation | Host features, run 01 | Masked features, run 02 |
|---|---:|---:|
| CPUID BMI1 / ABM | 1 / 1 | 0 / 0 |
| Linux BMI1 / ABM | 1 / 1 | 0 / 0 |
| Prefixed cases matching count result and CF/ZF | 384 | 384 |
| Count profile only | 288 | 288 |
| Both count and defined scan profiles | 96 | 96 |
| Scan profile only / neither profile | 0 / 0 | 0 / 0 |
| Native BSF/BSR zero controls | 64 | 64 |

The 96 ambiguous observations are TZCNT inputs top-bit, 16 and top-bit|16:
their value/ZF also match BSF, whose CF is undefined. They establish no
legacy execution. The other TZCNT inputs distinguish the profiles through
ZF; all LZCNT inputs distinguish them. For zero, both count instructions
return the width with CF=1/ZF=0. For input one, TZCNT returns 0 with CF=0/ZF=1,
while BSF returns 0 with ZF=0. For input 16, 32-bit LZCNT returns 27 versus
BSR's index 4. Every legacy zero control observes the complete initial
destination retained, including its upper half in 32-bit forms, with CF=1
and ZF=1. That destination/CF observation is not an architectural promise.
`expected_scan=4294967295` on zero BSR rows is the unused unsigned formula
sentinel; zero scan destinations are deliberately excluded from comparison.

All calls stay on CPU 1 with explicit page-fault count zero and matching
before/after context. Task preempt count is 1; timer counts are 65,537/65,538
(225/159 calls in run 01, 198/186 in run 02), with `in_hardirq()`=65,536.
Elapsed medians below are nanoseconds around STC, the instruction and SETcc,
including clock reads; they are not instruction cycle costs.

| Boot/context | BSF | BSR | TZCNT | LZCNT |
|---|---:|---:|---:|---:|
| Host / task | 30 | 30 | 30 | 30 |
| Host / hard timer | 30 | 40 | 30 | 40 |
| Masked / task | 30 | 30 | 30 | 30 |
| Masked / hard timer | 30 | 40 | 40 | 40 |

The 200 ns / 260 ns maxima remain in the CSV. Timer-wait medians are
526,470 / 527,105 ns, with ranges 512,430–567,650 / 511,680–611,970 ns,
including the programmed 500,000 ns. Both original guest archives pass
full gzip checksums. There are no build warnings, guest BUG/WARNING,
clock-watchdog notices, decoder errors or archive recoveries. Independent
Python analysis recomputes every count/index and classification, checks
complete input coverage and context, matches all 1,540 raw setup/case/result
records field-for-field, and compares paired semantic observations.

**What it teaches.** On this AMD/KVM setup, clearing advertised BMI1/ABM
does not select legacy instruction semantics. A masked guest can exercise
software feature selection, but these fixed encodings still execute modern
count behavior. Passing this guest cannot establish old-processor correctness
of emitted instructions or their flag use. The Intel references document
the fallback on processors lacking support: [TZCNT, p. 4-681](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=683)
and [LZCNT, p. 3-549](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=651).
This experiment does not run such a processor, test feature-dispatch code,
establish a general KVM rule for other instructions, or measure a compiled
replacement. Verifier result bounds must come from defined source semantics;
observed legacy zero retention supplies no safe bound.

**Evidence.** This README analyzes both raw directories
`results/px3-bit-count-cpuid-mask-20261010-01/` and
`results/px3-bit-count-cpuid-mask-20261010-02/`.
Each retains compressed console, complete guest archive, build log,
module/disassembly, frozen headers, config/compiler facts, commands and
audit summary. [Adjacent CSV](measurements.csv): 1,544 data rows, 267,313 bytes,
covering both runs. [Lesson](../../../../../archive/lessons/cpuid-mask-is-not-bit-count-emulation.md).
Canonical IR, BTF and images were neither copied nor changed. No whole-image
batch ran.

```sh
python3 experiments/proto/archive/native-abi/bit-count-cpuid-mask/run.py \
  --out results/px3-bit-count-cpuid-mask-<new-host-run>
python3 experiments/proto/archive/native-abi/bit-count-cpuid-mask/run.py \
  --cpu-model host,-bmi1,-abm \
  --out results/px3-bit-count-cpuid-mask-<new-masked-run>
```
