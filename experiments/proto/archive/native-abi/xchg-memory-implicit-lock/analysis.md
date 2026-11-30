# Memory XCHG is indivisible without an explicit LOCK prefix

**Question.** Does a memory XCHG without an explicit LOCK prefix preserve
an indivisible exchange across four vCPUs? Can separate loads/stores with
MFENCE provide the same returned values?

**Setup.** Four kernel workers are bound before wakeup to CPUs 0–3. Each
trial starts with the same aligned, ordinary RAM word. Workers exchange
distinct incoming values `0xdecafbad00000001` through `...04`. The module
runs 128 trials per control at 32 and 64 bits. A start rendezvous admits
all four workers before measured operations. Workers publish observations
with release stores; the coordinator acquires all four before resetting
state. Threads are joined before module removal.

| Control | Worker operation |
|---|---|
| Implicit lock | XCHG register,memory, no LOCK prefix |
| Explicit lock | LOCK XCHG register,memory |
| Fenced split | MOV load; MFENCE; all-four-loads rendezvous; MFENCE; MOV store |

The split rendezvous deliberately forces all four loads to finish before
any write. It constructs a legal conflicting schedule for a proposed split
exchange; it is not a measurement of spontaneous race frequency. Its atomic
rendezvous also strengthens ordering without combining the operand read and
write. No such rendezvous occurs inside either XCHG.

The 64-bit word starts at zero. The 32-bit word starts at
`0xa5a5a5a500000000`, retaining its upper half during narrow writes. Neighbor
words contain checked guards. Native C reconstructs a serial chain from the
old values; independent Python enumerates all 24 possible worker orders and
compares each complete returned value and final memory. Context checks cover
CPU, preempt count, IRQ, hardirq and page-fault disable state before/after.
Disassembly contains both widths, the unprefixed and F0-prefixed XCHGs,
and the split loads, fences and stores.

GCC 13.3.0 builds against frozen `b809cfaaf37b` headers. The existing image
is read in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2 runs
real KVM, `-cpu host`, four vCPUs and 512 MiB. The guest reports AuthenticAMD,
AMD EPYC 7R12. No LLVM replacement, BPF compilation, verifier admission or
BPF JIT ran.

**Result.** The final guest completes 768 trials and 3,072 worker operations.
All independently recomputed outcomes, guards, contexts and timeout checks
pass. The deliberately non-atomic control's impossible exchange histories
are expected observations.

| Observation | Trials |
|---|---:|
| Unprefixed XCHG fitting one complete serial exchange order | 256 of 256 |
| Explicit LOCK XCHG fitting one complete serial exchange order | 256 of 256 |
| Fenced split exchange fitting any serial exchange order | 0 of 256 |
| Every control ending with a valid worker token in memory | 768 of 768 |

Each atomic trial returns the initial value exactly once and four distinct
old values overall. Each split trial returns zero four times; only one
exchange in a serial order could see the initial zero. The final token is
therefore insufficient evidence of an exchange's correctness. Split final
writers are CPU 0/1/2/3 in 92/54/59/51 trials. All 1,536 narrow returns
zero-extend their register; all 384 narrow trials retain memory's upper
`0xa5a5a5a5`. No guard changes occur. All four workers stay on their assigned
CPUs with preempt count 1, IRQs enabled, no hardirq and page-fault disable
count zero; every context comparison passes.

| Worker elapsed median, ns | Unprefixed XCHG | LOCK XCHG | Fenced split |
|---|---:|---:|---:|
| 32 bits | 610 | 580 | 1,770 |
| 64 bits | 620 | 630 | 1,770 |

Elapsed time includes clocks, dispatch and contention. Split times also
include its read rendezvous and fences. These are not isolated instruction
cycles, native/BPF overhead or evidence of a prefix performance advantage.
Operation maxima are 7,050 ns for XCHG and 35,840 ns for split exchange;
causes were not traced. Complete trial medians, including worker wakeup
and joining observations, range from 42,340 to 43,775 ns; maximum is
137,330 ns. No final-build warning, guest BUG/WARNING, watchdog notice,
probe timeout or extraction error occurs. All 2,306 raw semantic records
match the CSV; maximum message length is 355 characters.

The initial attempt stopped at host module compilation. Its local chain
cursor was named `current`, which Linux expands to `get_current()`.
GCC emitted four errors: a non-prototype declaration, conflicting function
type and two non-lvalue assignments. Renaming it to `chain_value` produced
the final build/run above. The initial run makes no KVM execution claim;
its original source and all error rows remain available.

**What it teaches.** A compiler must recognize a memory XCHG's implicit
atomicity from its operand form, even when no LOCK prefix appears. Barriers
order accesses but do not make a separate read/write pair indivisible.
The [primary XCHG reference](https://cdrdv2-public.intel.com/789589/334569-sdm-vol-2d.pdf#page=30)
documents implicit locking for memory operands. The serial-order audit is
a bounded native observation on this AMD guest, not a general concurrency
proof. This tests aligned ordinary RAM only; faults, MMIO, unaligned or
narrower accesses, interrupt entries and compiled replacements remain
unmeasured. It changes no product compiler or verifier rule.

**Evidence.** This README analyzes both
`results/px3-xchg-memory-implicit-lock-20261010-01/` (host build failure,
six compressed raw files) and
`results/px3-xchg-memory-implicit-lock-20261010-02/` (final KVM run,
12 compressed raw files). [Adjacent CSV](measurements.csv): 777 data rows,
219,182 bytes; five initial diagnostic rows and 772 final rows. Raw retains
original failed source, build inputs/logs, module/disassembly, console/archive,
commands, configuration/compiler facts and independent audit. All compressed
checksums pass; raw is retained. Lessons:
[implicit locking](../../../../../archive/lessons/memory-xchg-is-atomic-without-lock-prefix.md)
and [the current macro](../../../../../archive/lessons/linux-current-macro-is-not-a-local-variable.md).
No canonical IR, BTF or image was copied or changed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/native-abi/xchg-memory-implicit-lock/run.py --out results/px3-xchg-memory-implicit-lock-<new-run>
python3 experiments/proto/archive/native-abi/xchg-memory-implicit-lock/analyze.py --out results/px3-xchg-memory-implicit-lock-<new-run>
```
