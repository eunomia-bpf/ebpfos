# A word rotate swaps bytes but changes the following carry consumer

**Question.** Can a compiler expand a 16-bit big-endian load with an
8-bit word rotate while preserving live flags and the next carry consumer?
Does exchanging AL/AH preserve those effects instead?

**Setup.** A native module compares three explicit sequences. Every fault
fixup sets status one and skips conversion; successful status is zero.
Complete flags are captured before and after the sequence, then a real
`ADCQ $0` consumes CF into a separate receiver initialized to
`0x5555000011110000`.

| Control | Successful path | Fault path |
|---|---|---|
| Native | MOVBE memory→AX | Set status; skip to capture/ADC |
| Rotate | MOV memory→AX; ROR AX,8 | Set status; skip to capture/ADC |
| Exchange | MOV memory→AX; XCHG AL,AH | Set status; skip to capture/ADC |

Eight source words are `0`, `1`, `0x80`, `0xff`, `0x100`, `0x8000`,
`0xffff`, `0x1234`. Initial full RAX is `0xdecafbad12345678 XOR pattern*0x101`.
Flags begin either all clear or all set across CF/PF/AF/ZF/SF/OF, seeded
with ADD/SAHF before a flag-neutral MOV restores full RAX. Ordinary asm
operands bind after the clock call. A mapped page contains checked guards
and the source word in its final two bytes. Loads either end at the page
boundary, start on its unmapped guard, or cross the boundary by one byte.
PTE checks establish the mapping; `page_fault_kernel` records real faults.
Each control runs on CPU 1 in a preemption-disabled task and a pinned
500-microsecond hard timer. The worker is bound before wakeup and joined
before page release. Disassembly retains MOVBE, ROR, AL/AH exchange, the
success-only conversions and all three ADC consumers.

GCC 13.3.0 builds against frozen `b809cfaaf37b` headers. QEMU 8.2.2 runs
real KVM, `-cpu host`, four vCPUs and 512 MiB, reading the existing image
in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42. The guest reports
AuthenticAMD, AMD EPYC 7R12 and MOVBE support. No LLVM replacement,
BPF compilation, verifier admission or BPF JIT ran.

**Result.** One guest completes 96 three-control comparisons: 288 operations
and ADC consumers, including 144 hard timers, 96 mapped successes and
192 actual page faults. Independent byte-based value, defined-flag, consumer,
fault, memory and context checks all pass.

| Observation | Count |
|---|---:|
| All three full register results agreeing | 96 of 96 comparisons |
| All fault paths preserving the complete original RAX | 192 of 192 |
| Upper 48 register bits retained | 288 of 288 |
| Mapped rotate cases changing CF and the following ADC result | 16 of 32 |
| Native/exchange calls preserving complete flags | 192 of 192 |
| Mapped rotate cases changing undefined OF, observed only | 16 of 32 |

For mapped loads ROR sets CF to source bit 7, independent of incoming CF.
The changed receiver is one larger in six comparisons and one smaller in
ten. For example, source `0x1234` becomes AX=`0x3412` in every control.
With initial CF set, MOVBE and exchange produce receiver
`0x5555000011110001`; rotate clears CF and produces `0x5555000011110000`.
Eight-bit rotation leaves OF undefined: its observed changes are retained,
but no expected OF value is asserted. Other flags retain their inputs.
Native and exchange match complete flags and consumers throughout; all
failed rotates skip conversion and retain flags too.

The 96 guard-start and 96 crossing faults have supervisor non-present-read
error code zero. Page contents and all before/after context checks agree.
Task preempt count is 1. Timers have hardirq count 65,536, IRQs disabled,
page-fault disable count zero and preempt counts 65,537 (71 calls) or
65,538 (73). All remain on CPU 1. There are no build warnings, guest
BUG/WARNING, extraction errors or probe timeouts. One boot clock-watchdog
remote-read timeout is retained in the CSV. All 866 semantic raw records
match the joined CSV; maximum message length is 373 characters.

| Elapsed median, ns | Native | Rotate | Exchange |
|---|---:|---:|---:|
| Task / mapped | 30 | 40 | 40 |
| Task / fault | 595 | 480 | 470 |
| Hard timer / mapped | 60 | 60 | 50 |
| Hard timer / fault | 935 | 960 | 920 |

These include clocks, dispatch, flag capture, ADC, tracepoint/filter bookkeeping
and recovery, with fixed control order. They are not instruction cycles or
native/BPF overhead. Maximum elapsed time is 78,640 ns in a task native
fault call; timer-wait median is 528,455 ns (523,670–2,451,920), including
the programmed 500,000 ns. Outlier causes were not traced.

**What it teaches.** Equal swapped words do not justify replacing a
flag-preserving load with a rotate when carry remains live. The compiler
must preserve that flag or choose a sequence that leaves it unchanged.
The [BSWAP reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=214)
defines 32/64-bit swaps and leaves the 16-bit form undefined;
[rotate semantics](https://cdrdv2-public.intel.com/868141/253667-089-sdm-vol-2b.pdf#page=535)
change CF and leave count-eight OF undefined. AL/AH exchange works here,
but requires a suitable legacy byte-register pair; arbitrary register
allocation was not tested. This exchange is between registers and makes
no memory atomicity claim. Other processors and compiled replacements
remain unmeasured.

**Evidence.** This README analyzes
`results/px3-word-byte-swap-carry-20261010-01/`.
[Adjacent CSV](measurements.csv): 293 data rows, 85,227 bytes, including
the watchdog notice. All 12 compressed raw files are retained: build
inputs/logs, module/disassembly, original console/archive, commands,
configuration/compiler facts and independent audit. Checksums pass.
[Lesson](../../../../../archive/lessons/word-byte-swap-rotate-changes-carry.md).
No canonical IR, BTF or image was copied or changed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/native-abi/word-byte-swap-carry/run.py --out results/px3-word-byte-swap-carry-<new-run>
python3 experiments/proto/archive/native-abi/word-byte-swap-carry/analyze.py --out results/px3-word-byte-swap-carry-<new-run>
```
