# Register compare/exchange writes depend on the comparison

**Question.** Which complete registers and flags does CMPXCHG change when
its source/destination share a register with each other or the accumulator?
Does a failed 32-bit register comparison clear the destination's upper bits?

**Setup.** A native module runs four register forms at 8/16/32/64 bits:

| Form | Source | Explicit destination |
|---|---|---|
| 0 | separate source register | separate destination register |
| 1 | accumulator | separate destination register |
| 2 | separate source register | accumulator |
| 3 | destination itself | separate destination register |

The accumulator is AL/AX/EAX/RAX. Eight accumulator/destination pairs are
`(0,0)`, `(0,1)`, `(1,0)`, `(sign,sign-1)`, `(sign-1,sign)`, `(mask,mask)`,
`(mask,0)` and `(16,15)`. The separate source is `0x123456789abcdef0`
truncated to width. All narrow registers start with distinct nonzero upper
patterns. Each form uses two six-flag seeds, `0x895` and `0x40`; a flag-neutral
MOV restores the complete accumulator after SAHF. Disassembly contains
all sixteen CMPXCHG forms and full-width output capture. No LOCK prefix or
memory operand is involved.

Every input runs on CPU 1 in a preemption-disabled task and a pinned
500-microsecond hard timer. Native C initially predicted an unconditional
width-sized destination write, including on mismatch. That was a hypothesis
based on the [Intel pseudocode's failure assignment](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=283).
It was rejected by this execution and remains in `expected_d`, `value_errors`
and the module verdict. Independent Python separately checks the observed
conditional register writes, pre-operation operand snapshots and all flags
from subtraction, using signed arithmetic and low-nibble borrow checks.

GCC 13.3.0 builds against frozen `b809cfaaf37b` headers. The existing image
is read in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC with GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2
runs real KVM with `-cpu host`, four vCPUs and 512 MiB. The guest reports
AuthenticAMD, AMD EPYC 7R12 and SAHF. No LLVM replacement, BPF compilation,
verifier admission or BPF JIT ran.

**Result.** One guest contains two complete initialization invocations.
Each runs 512 operations and 256 actual hard timers, with 224 successful
comparisons and 288 mismatches. Each reports 72 failures of the initial
destination-write hypothesis, returns EINVAL, and the guest exits 1. The
[previously observed BusyBox retry](../../../../../archive/lessons/busybox-insmod-retries-failed-module-init.md)
explains why one insmod command can produce two initializations; syscall
identities were not traced here. CSV invocation ordinals retain both.

| Observation across both invocations | Count |
|---|---:|
| Failed 32-bit comparisons retaining complete destination | 144 of 144 |
| Failed 32-bit comparisons clearing accumulator upper bits | 144 of 144 |
| Successful 32-bit comparisons retaining accumulator when it is not the destination | 48 of 48 |
| Accumulator-as-destination forms matching their own original value | 256 of 256 |
| Independently checked full-register observations | 3,072 |
| Independently checked six-flag results | 1,024 |

The only original-model failures are the 144 destination-upper-bit
predictions. For example, a 32-bit mismatch with accumulator low bits zero
and destination `0x8765432100000001` returns accumulator `0x1` and preserves
the entire destination, rather than returning destination `0x1`.
On success, the source's original low bits reach the destination; the
accumulator retains its full value unless it is that destination. With the accumulator
as source, successful cases store its matching low value; the separate
source register stays unchanged. Form 2 always
compares the accumulator with itself and then replaces it with the source.
Form 3's successful same-value 32-bit write still clears destination upper
bits; its failed comparison preserves them.

All flags describe the original accumulator-minus-destination comparison.
There are 384 ZF-set cases with a nonzero final destination; flags therefore
cannot be reconstructed from the exchanged value. All 192 signed-overflow
cases match independent subtraction. In the observed conditional model,
256 actual 32-bit writes zero-extend, 512 untouched register observations
retain their nonzero upper bits, and 512 writes at 8/16 bits preserve upper
bits. At these smaller widths, unchanged upper bits do not reveal whether
an internal same-value write occurred.

All CPU, before/after context, page-fault, flag and timeout checks pass.
Task preempt count is 1. Every timer has `in_hardirq()`=65,536 and IRQs
disabled; preempt counts are 65,537 (273 cases) or 65,538 (239). Task elapsed
medians for forms 0–3 are 30/30/40/40 ns, timer medians 40/50/50/50 ns.
These include clocks, dispatch, flag seeding/capture and stores, not
instruction cycles or a native/BPF comparison. Maximum is 440 ns.
Timer-wait median is 527,960 ns (511,530–589,020), including the programmed
500,000 ns. There are no build warnings, guest BUG/WARNING, watchdog
notices or missing records. All 3,076 raw semantic records match the joined
CSV; maximum message length is 327 characters. Original archive and all
compressed outputs pass gzip checksums.

**What it teaches.** A same-value assignment in instruction pseudocode is
insufficient evidence for a width-sized register write. Register and memory
forms need separate measured effects; the [earlier read-only memory control](../cmpxchg-readonly-mismatch/analysis.md)
observed write permission checks even on mismatch. The compiler needs original
operand values, the selected destination/accumulator write, its width and
comparison flags. This native AMD result does not establish Intel behavior,
other processor behavior, memory atomicity or compiled-replacement admission.

**Evidence.** This README analyzes
`results/px3-cmpxchg-register-aliases-20261010-01/`. Compressed raw retains
both invocations, original failed module source, runner, build inputs/log,
module/disassembly, console/archive, commands, configuration/compiler facts
and independent audit. The published module retains its rejected expectation
with an explanatory comment; it is expected to fail that hypothesis again.
No corrected guest run was needed to answer the question.
[Adjacent CSV](measurements.csv): 1,031 data rows, 290,469 bytes, including
both failed original-model verdicts and the guest exit/error.
[Lesson](../../../../../archive/lessons/cmpxchg-register-failure-retains-destination-upper-bits.md).
Canonical IR, BTF and images were neither copied nor changed. No whole-image
batch ran.

```sh
python3 experiments/proto/archive/native-abi/cmpxchg-register-aliases/run.py --out results/px3-cmpxchg-register-aliases-<new-run>
# The native hypothesis returns EINVAL; audit the retained observations:
python3 experiments/proto/archive/native-abi/cmpxchg-register-aliases/analyze.py --out results/px3-cmpxchg-register-aliases-<new-run>
```
