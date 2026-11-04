# A failed load must skip byte conversion when its old destination is retained

**Question.** Does expanding a big-endian MOVBE load into a fault-recovering
MOV followed by BSWAP preserve the destination when the load faults? Where
must the exception continuation resume?

**Setup.** A native module executes three explicit sequences at both 32 and
64 bits. Their exception-table entries use Linux's ordinary register-preserving
fixup. Each status starts at zero; the fault path sets it to one.

| Control | Successful path | Fault continuation |
|---|---|---|
| Native | MOVBE; jump to end | Set status; end |
| Always convert | MOV; jump to BSWAP; BSWAP | Set status; BSWAP |
| Convert on success | MOV; BSWAP; jump to end | Set status; end |

One allocated page is mapped with a real unmapped guard page after it.
The last mapped eight bytes are `ef cd ab 89 67 45 23 01`; earlier words
contain a checked guard value. Operands either end at the page boundary,
start on the unmapped page, or cross the boundary halfway through the load.
PTE inspection confirms the allocated mapping and absent guard. A filtered
`page_fault_kernel` tracepoint observes actual faults at the guard address,
including for crossing operands whose starting address is still mapped.

Four initial complete destination values are `0`, `0xdecafbad12345678`,
`0x0123456789abcdef` and `0x12212112`. Arithmetic flags start either all clear
or all set, using ADD/SAHF without changing IF. Complete flags are captured
before and after the protected sequence. Each input/control runs on CPU 1
in a preemption-disabled task and a pinned 500-microsecond hard timer.
The worker is bound before wakeup and joined before freeing the page.
C checks values, fault records, flags, page contents and context. Python
independently constructs results from byte sequences, joins the three
controls, and checks every raw field against the adjacent CSV. Disassembly
retains both MOVBE widths and both distinct fault continuations for each
MOV/BSWAP width. No C access reads the guard page.

GCC 13.3.0 builds against frozen `b809cfaaf37b` headers. The existing image
is read in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC with GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2
runs real KVM with `-cpu host`, four vCPUs and 512 MiB. The guest reports
AuthenticAMD, AMD EPYC 7R12 and MOVBE support. No LLVM replacement, BPF
compilation, verifier admission or BPF JIT ran.

**Result.** One guest completes 96 three-control comparisons: 288 operations,
144 actual hard timers, 96 mapped successes and 192 real page faults. All
independent expected-value, flag, fault, memory, context and timeout checks
pass; the unsafe control's differing results are predicted observations.

| Observation | Count |
|---|---:|
| Native and guarded fault paths retaining the complete old destination | 128 of 128 |
| Unsafe fault paths differing from native | 40 of 64 |
| Unsafe 32-bit fault paths differing | 16 of 32 |
| Unsafe 64-bit fault paths differing | 24 of 32 |
| Unsafe 32-bit faults clearing initially nonzero upper bits | 16 |
| Mapped 32-bit successes zero-extending the destination | 48 |
| All three controls agreeing on mapped results | 32 comparisons |
| Complete before/after flags agreeing | 288 of 288 |

The unsafe fault path swaps the old destination even though the load failed.
At 32 bits, BSWAP also clears the upper register half. For example, a failed
load starting with `0xdecafbad12345678` leaves native and guarded results
unchanged, but the unsafe expansion returns `0x78563412` at 32 bits or
`0x78563412adfbcade` at 64 bits. Status is one for all three. Zero inputs
coincide despite executing the unwanted conversion; the narrow palindromic
input also coincides. Successful-path equivalence alone misses the trap.

There are 96 guard-start and 96 crossing faults, each classified as a
supervisor read of a non-present page (error code zero). Crossing loads
publish no partial register result in the native/guarded controls. Every
fault enters with IRQs disabled; all hard-timer observations have
`in_hardirq()`=65,536, IRQs disabled and page-fault disable count zero.
Task preempt count is 1. Timer preempt counts are 65,537 (96 operations)
or 65,538 (48). CPU and before/after context stay unchanged throughout.
No build warnings, guest BUG/WARNING, watchdog notices, timeouts or extraction
errors occur. All 866 raw semantic records match the CSV; maximum message
length is 350 characters. All compressed outputs pass gzip checksums.

Elapsed medians, in nanoseconds, include clocks, dispatch, flag capture,
tracepoint/filter bookkeeping and exception recovery. They are neither
instruction cycles nor a native/BPF comparison; fixed control ordering,
cold faults and guest interrupt work limit timing interpretation.

| Context / operand | Native | Always convert | Convert on success |
|---|---:|---:|---:|
| Task / mapped | 40 | 40 | 40 |
| Task / fault | 470 | 490 | 495 |
| Hard timer / mapped | 65 | 60 | 70 |
| Hard timer / fault | 1,205 | 1,165 | 1,310 |

Largest observed elapsed value is 8,130 ns in the task unsafe fault control;
its cause was not traced. Timer-wait median is 531,800 ns
(517,680–609,670), including the programmed 500,000 ns.

**What it teaches.** A compiler must preserve the failed-load continuation
as well as the successful value. For a load that retains its old destination
on failure, conversion belongs only on the success path. An exception-table
entry covering the MOV alone does not make an unconditional conversion
correct. A KOperation returning value plus status needs an explicit failure
value contract: preserving, clearing or leaving that value unspecified are
different choices. If the failure value is unspecified and unused, this
particular value difference need not violate that contract. A scalar result
and status also establish no pointer validity. The documented
[MOVBE conversion and fault behavior](https://cdrdv2-public.intel.com/868141/253667-089-sdm-vol-2b.pdf#page=53)
provide the instruction reference; fault-path register retention and costs
here are measured on this AMD guest. Other processors, 16-bit MOVBE,
faulting stores, user mappings and compiled replacements remain unmeasured.

**Evidence.** This README analyzes
`results/px3-movbe-fault-conversion-20261010-01/`. Compressed raw retains
build inputs/logs, module/disassembly, console/original archive, commands,
configuration/compiler facts and independent audit.
[Adjacent CSV](measurements.csv): 292 data rows, 70,719 bytes.
[Lesson](../../../../../archive/lessons/byte-conversion-must-follow-successful-faulting-load.md).
Raw is retained. Canonical IR, BTF and images were neither copied nor changed.
No whole-image batch ran.

```sh
python3 experiments/proto/archive/native-abi/movbe-fault-conversion/run.py --out results/px3-movbe-fault-conversion-<new-run>
python3 experiments/proto/archive/native-abi/movbe-fault-conversion/analyze.py --out results/px3-movbe-fault-conversion-<new-run>
```
