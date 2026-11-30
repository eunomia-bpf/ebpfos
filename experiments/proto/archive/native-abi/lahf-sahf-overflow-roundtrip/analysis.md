# A LAHF/SAHF round trip does not restore overflow after arithmetic

**Question.** Can LAHF/SAHF replace a full flags save/restore around
flag-changing code, including a following overflow consumer? Which
accumulator bits and context information survive?

**Setup.** A native module executes two controls with fresh inputs:

| Control | Save | Intervening code | Restore |
|---|---|---|---|
| Partial | LAHF; record complete RAX | XOR AL,AL | SAHF |
| Full | PUSHFQ; POP saved word | XOR AL,AL | PUSH saved word; POPFQ |

Both capture complete flags before and after, then execute SETO into a
separate byte. All 64 combinations of CF/PF/AF/ZF/SF/OF are seeded through
ADD/SAHF. A flag-neutral MOV restores the test accumulator before each
control. Four initial low words, `0`, `0x5501`, `0xaa7f`, `0xff80`, sit
below upper bits `0xdecafbad12340000`. RAX and all scratch registers are
normal asm operands, bound after the clock call. The full control restores
only its just-captured flags, including the context's original IF. Disassembly
retains both sequences and their SETO consumers.

Every input runs on CPU 1 in a preemption-disabled task and a pinned
500-microsecond hard timer. Native C checks full registers, restored flags,
SETO results and context. Independent Python enumerates named flags,
constructs the saved byte, checks complete flags and matches inputs differing
only in OF or context. Three short records per comparison retain all fields.

GCC 13.3.0 builds against frozen `b809cfaaf37b` headers. The existing image
is read in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC with GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2
runs real KVM with `-cpu host`, four vCPUs and 512 MiB. The guest reports
AuthenticAMD, AMD EPYC 7R12 and long-mode LAHF/SAHF support. No LLVM
replacement, BPF compilation, verifier admission or BPF JIT ran.

**Result.** One guest completes 512 comparisons, 1,024 executed controls
and SETO consumers, including 256 actual hard timers. All expected-value,
flag, consumer, context and timeout checks pass.

| Observation | Count |
|---|---:|
| Partial round trips losing an initially set OF | 256 of 512 |
| Different following SETO results | 256 of 512 |
| Opposite-OF input pairs with identical partial saved RAX | 256 pairs |
| Task/timer pairs with identical partial save but full saved IF differing | 256 pairs |
| Partial-control AH differing from its original value | 512 of 512 |
| Full-control AH retaining its original value | 512 of 512 |

LAHF encodes five flags in AH, with bit 1 set and bits 3/5 clear: only 32
unique saved bytes occur across 64 six-flag states. XOR clears OF; SAHF
restores the five encoded flags while leaving that current OF clear.
The full control restores all captured flags in this setup. SETO returns
zero after every partial control and the original OF after the full control.
This is a loss during the intervening arithmetic, not a claim that SAHF
itself clears OF.

Partial saved RAX retains the original AL and bits above AH. After XOR,
AL is zero in both controls; all 1,024 final upper-register observations
retain bits above the low word. The full control changes complete RAX in
384 comparisons solely because their original AL was nonzero. Partial AH
contains the packed flags, so all 512 tested accumulator values change.

Each task/timer pair's full saved flags differs by `0x200` (IF), while the
partial saved RAX is identical. Both controls retain the original IF during
this experiment; restoring a changed IF was not tested. A packed five-flag
byte therefore did not identify which interrupt-enable context produced it.

CPU 1, page-fault count zero and before/after context agree throughout.
Task preempt count is 1. Every timer has `in_hardirq()`=65,536 and IRQs
disabled; preempt counts are 65,537 (117 comparisons) or 65,538 (139).
Task elapsed medians are 30 ns partial / 40 ns full; timer medians are
40 ns for both. Maximum is 530 ns. These include clocks, dispatch,
flag seeding/capture, save/restore, SETO and stores, not instruction cycles
or a native/BPF comparison. Timer-wait median is 527,900 ns
(511,720–587,390), including the programmed 500,000 ns.

No build warnings, guest BUG/WARNING, watchdog notices, timeouts or extraction
errors occur. All 1,538 raw semantic records match the joined CSV; maximum
message length is 391 characters. Original archive and all compressed
outputs pass gzip checksums. Independent analysis checks both full flags,
accumulators, saved values and consumers for every comparison.

**What it teaches.** Saved machine-state representations need explicit
contents and effects. LAHF's byte cannot supply an overflow bit or identify
IF; saving it also writes AH. A compiler must preserve any other live flags
separately and account for that register write. These measured properties
agree with the documented [LAHF encoding](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=616)
and [SAHF flag set](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=582).
Other processors, a changed IF, arbitrary privileged flags, CPUID-off
execution and compiled replacements remain unmeasured.

**Evidence.** This README analyzes
`results/px3-lahf-sahf-overflow-roundtrip-20261010-01/`. Compressed raw
retains build inputs/logs, module/disassembly, console/original archive,
commands, configuration/compiler facts and independent audit.
[Adjacent CSV](measurements.csv): 516 data rows, 161,056 bytes.
[Lesson](../../../../../archive/lessons/lahf-sahf-saves-five-flags-and-clobbers-ah.md).
Canonical IR, BTF and images were neither copied nor changed. No whole-image
batch ran.

```sh
python3 experiments/proto/archive/native-abi/lahf-sahf-overflow-roundtrip/run.py --out results/px3-lahf-sahf-overflow-roundtrip-<new-run>
python3 experiments/proto/archive/native-abi/lahf-sahf-overflow-roundtrip/analyze.py --out results/px3-lahf-sahf-overflow-roundtrip-<new-run>
```
