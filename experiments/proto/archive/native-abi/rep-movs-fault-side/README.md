# REP copy fault side and coupled pointer progress

**Question.** Which fault does `REP MOVSQ` expose when source, destination or
both become unmapped, and what source/destination/count state accompanies the
completed prefix?

**Setup.** A native Linux module uses two separate writable mapped pages,
with actual page entries confirming unmapped guards above and below each.
Sixteen trials run eight layouts in both directions, directly in a
preemption-disabled task with IRQs enabled and from a pinned 500-microsecond
hard timer with IRQs disabled. The worker is bound to CPU 1 before startup.
Each trial initializes every source word to `seed XOR word_index` and every
destination word to a distinct guard value. The seed varies by trial.

One `REP MOVSQ` is protected by the stock default exception-table type.
Its continuation changes only software status. The `page_fault_kernel`
observer records the actual address, hardware error code, frame RSI/RDI/RCX,
saved DF/IF and live context; it neither handles nor suppresses the fault.
Separate clear/set-DF assembly windows capture returned DF, then restore
clear DF before C code on the backward path. Each trial checks all 512 words
of each mapped page, progress registers and before/after context. Cancellation,
worker joining and tracepoint synchronization precede storage release.

GCC 13.3.0 builds against frozen `b809cfaaf37b` headers. The existing image
is read in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC with GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2 uses
real KVM, `-cpu host`, four vCPUs and 512 MiB; the guest reports AuthenticAMD,
AMD EPYC 7R12. No BPF compiler, verifier admission or BPF JIT execution was
part of this native control.

**Result.** All 512 cases / 256 actual hard timers completed with zero
memory, source, register or context mismatches and no timeouts. There were
384 real page faults, 128 normal completions and 640 completed word copies.
Each mode below contains 64 cases (both directions and both contexts).

| Mode | Requested words | Completed words | Remaining RCX | Fault observed |
|---|---:|---:|---:|---|
| 0: both ranges mapped | 4 | 4 | 0 | None |
| 1: source guard after two words | 4 | 2 | 2 | Source read, code 0 |
| 2: destination guard after two words | 4 | 2 | 2 | Destination write, code 2 |
| 3: both guards after two words | 4 | 2 | 2 | Source read, code 0 |
| 4: zero count, both initially unmapped | 0 | 0 | 0 | None |
| 5: both initially unmapped | 1 | 0 | 1 | Source read, code 0 |
| 6: source initially unmapped | 1 | 0 | 1 | Source read, code 0 |
| 7: destination initially unmapped | 1 | 0 | 1 | Destination write, code 2 |

Mapped starting offsets are 64 forward / 88 backward; partial ranges start
at 4,080 / 8; immediately unmapped ranges start at 4,096 / -8. All offsets
are bytes relative to that range's own page. In every partial case **both**
pointers advance +16 / -16, even when only one range reaches its guard.
Frames and returned progress registers agree. Exactly the two completed
destination words retain the requested source values; the other 510 remain
unchanged. Full copies advance both pointers +32 / -32. Immediate faults
and zero-count calls advance neither pointer. All source words remain intact.

All 128 both-invalid cases report the source guard, never the destination
guard; those cases deliberately observe priority without assuming it in the
guest verdict. Across the whole run there are 256 source-read faults and
128 destination-write faults. Hardware codes 0/2 classify nonpresent
supervisor read/write respectively. Saved DF matches the copy direction;
live handler DF is clear and IRQs are disabled. Saved IF is 1 for task
faults and 0 for timer faults. Returned DF matches direction, then ambient
DF is clear. All operations stay on CPU 1 with explicit page-fault count zero.
Task preempt count is 1; timer counts are 65,537 (139 calls) / 65,538 (117),
with `in_hardirq()`=65,536. Every before/after context matches.

Elapsed medians below are nanoseconds, including clock reads, observation and
stock fault handling where applicable. Backward windows also set/clear DF.
These are neither instruction cycle costs nor a native/BPF speed comparison.

| Context/direction | Full mapped | Source partial | Destination partial | Both partial | Zero count |
|---|---:|---:|---:|---:|---:|
| Task / forward | 40 | 505 | 500 | 500 | 40 |
| Task / backward | 80 | 625 | 590 | 600 | 80 |
| Hard timer / forward | 60 | 890 | 900 | 885 | 40 |
| Hard timer / backward | 110 | 980 | 990 | 995 | 80 |

All individual samples, including the 80,550 ns maximum, remain in the CSV.
Timer-wait median is 530,965 ns (525,420–571,950), including the programmed
500,000 ns. There are no compiler/objtool warnings, guest BUG/WARNING or
clock-watchdog notices. The original archive's full gzip checksum passes;
no recovery or second boot was needed. Independent Python analysis walks
word pairs until either range leaves its page, reproduces every progress
result and four-word destination snapshot, and matches all 514 raw
setup/case/result records field-for-field to the CSV.

**What it teaches.** A copy operation couples read authority, write authority,
two updated pointers and a remaining count. A common error status alone loses
which access faulted and how far both ranges progressed. A whole-range
precheck would skip the observed completed copies; changing access order can
change the reported fault in these both-invalid controls. The
[Intel REP reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=553)
(pp. 4-550–551) describes count-controlled execution and pointer/count state
at interruption. Its progress description agrees with this AMD guest; this
experiment establishes no universal source-versus-destination fault priority.
The [stock default fixup](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/mm/extable.c#L33)
redirects IP without resetting RSI/RDI/RCX for this entry. Typed bounds and
source exception conventions remain obligations of any compiled operation.
Remapping/resumption, overlap, unaligned cross-page elements, other element
or address sizes, MMIO, MCE, NMI and other processors remain unmeasured.

**Evidence.** [Key CSV](measurements.csv): 516 data rows, 155,120 bytes.
Raw `results/px3-rep-movs-fault-side-20261010-01/` retains compressed console,
complete guest archive, build log, module/disassembly, frozen headers,
config/compiler facts, commands and audit summary. This README analyzes that
run. Canonical IR, BTF and images were neither copied nor changed. No
whole-image batch ran. [Lesson](../../../../../archive/lessons/rep-copy-fault-side-and-dual-progress.md).

```sh
python3 experiments/proto/archive/native-abi/rep-movs-fault-side/run.py \
  --out results/px3-rep-movs-fault-side-<new-run>
```
