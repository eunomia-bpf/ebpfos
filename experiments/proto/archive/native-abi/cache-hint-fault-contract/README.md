# Prefetch and cache flush have different address-fault contracts

**Question.** Do PREFETCHT0, PREFETCHNTA and CLFLUSH accept the same
addresses and permissions? Can unchanged data bytes describe their effects?

**Setup.** A small native module maps one allocated page through writable
and read-only aliases, with CR0.WP enabled. Page-table inspection confirms
both aliases are present, share a PFN, and differ in write permission; the
guard immediately after the writable mapping is absent. Four selected
addresses are the aliases' final byte, that guard's first byte, and
`0x0100000000000000`, noncanonical for both 48- and 57-bit addressing.

Five actual instructions—PREFETCHT0, PREFETCHNTA, CLFLUSH, byte MOV load
and byte MOV store—run eight times per address in task context and eight
times from a pinned hard-timer callback: 320 calls / 160 interrupts. A
worker bound before wakeup to CPU 1 disables preemption during operations
and timer waits, joins each timer before reusing observations, and is joined
before module removal. Default exception-table entries redirect faults to
a MOV-only status stub. Flags and full RAX are captured; a page-fault
tracepoint records address, error code, saved RAX and entry context.
Only the live page is inspected after invalid-address calls.

GCC 13.3.0 builds against frozen `b809cfaaf37b` headers. QEMU 8.2.2 runs
real KVM with `-cpu host`, four vCPUs and 512 MiB, reading the existing
image in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC with GCC 13.3.0 / GNU ld 2.42. Guest vendor
is AuthenticAMD, AMD EPYC 7R12. No LLVM replacement, BPF compilation,
verifier admission or BPF JIT ran.

**Result.** One KVM guest completes every call with zero fixture failures.
Each table cell covers 16 calls, eight per context.

| Instruction | Writable byte | Read-only byte | Unmapped byte | Noncanonical address |
|---|---|---|---|---|
| PREFETCHT0 | No fault | No fault | No fault | No fault |
| PREFETCHNTA | No fault | No fault | No fault | No fault |
| CLFLUSH | No fault | No fault | Read page fault | Recovered fault; no page-fault trace |
| MOV load | Loads `0xa5` | Loads `0xa5` | Read page fault | Recovered fault; no page-fault trace |
| MOV store | Stores `0x5a` | Write-protection fault | Write not-present fault | Recovered fault; no page-fault trace |

All 128 prefetch calls complete without faults, including 64 invalid-address
calls. CLFLUSH completes through both mapped aliases without changing their
data bytes, including all 16 read-only calls; its 32 invalid-address calls
fault. There are 112 recoveries total: 64 traced page faults (32 read
not-present, error 0; 16 write not-present, error 2; 16 write protection,
error 3) and 48 noncanonical recoveries with no page-fault trace. The
instruction contract specifies #GP for the latter addresses; the fixture
does not separately trace that vector.

All full registers, live-page bytes, guards and before/after flags match
independent analysis. Only the 32 successful byte loads change RAX's low
byte; its upper 56 bits remain intact. Only the 16 writable stores change
the page's final byte, visible through both aliases. All 64 page-fault
frames retain the complete input RAX. Every call preserves its full flags.
Task entries have preempt count 1 and IRQs enabled; timer entries have
hardirq mask 65,536, preempt counts 65,537/65,538 and IRQs disabled.
Page-fault disable count is zero; all contexts restore their incoming state.
All 962 semantic log records match the CSV. No build warning, guest
BUG/WARNING, watchdog notice, timeout or extraction error occurs.

| CLFLUSH address | Task median, ns | Hard-timer median, ns |
|---|---:|---:|
| Writable | 40 | 55 |
| Read-only | 40 | 60 |
| Unmapped | 675 | 950 |
| Noncanonical | 3,900 | 4,595 |

Other instruction windows span 30–47,740 ns; the maximum overall is
84,210 ns in a task-context unmapped CLFLUSH. Timer waits have median
528,535 ns and maximum 575,200 ns, including the requested 500,000 ns delay.
Windows include clocks, flag capture and recovery, with no added completion
fence. They do not measure isolated instruction cycles, cache residency,
completed writeback or native/BPF overhead. Outlier causes are untraced.

**What it teaches.** Unchanged data bytes do not make a cache operation
non-faulting. A read-only mapping does not forbid CLFLUSH like a byte store;
successful prefetch does not establish that an address can be dereferenced.
Compiler effects must distinguish address faults, byte access permissions
and cache effects. The [primary CLFLUSH reference](https://cdrdv2-public.intel.com/812383/253666-sdm-vol-2a.pdf#page=272)
specifies byte-load permission checks; the
[prefetch reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=404)
describes an implementation-dependent hint. This bounded native AMD control
does not establish cache placement, persistence, ordering, other hints,
MMIO behavior, user-address behavior, NMI recovery or compiled replacements.

**Evidence.** This README analyzes
`results/px3-cache-hint-fault-contract-20261010-01/`: 12 compressed raw files,
including full guest logs, module, disassembly, build diagnostics and audit.
The adjacent [CSV](measurements.csv) has 324 rows / 93,109 bytes, retaining
every call, saved register, fault code, context and timing. Raw checksums pass;
raw remains retained. The [lesson](../../../../../archive/lessons/cache-flush-is-not-a-nonfaulting-prefetch.md)
records the differing machine effects. No canonical IR, BTF or image was
copied or changed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/native-abi/cache-hint-fault-contract/run.py --out results/px3-cache-hint-fault-contract-<new-run>
python3 experiments/proto/archive/native-abi/cache-hint-fault-contract/analyze.py --out results/px3-cache-hint-fault-contract-<new-run>
```
