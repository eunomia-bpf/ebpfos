# What a conditional move's predicate actually guards

Question: does a false memory CMOV suppress the source load and leave the
entire destination unchanged? Is a branch around MOV an equivalent sequence?

Setup: one native module in the existing four-vCPU, 512 MiB KVM guest.
A writable allocated page has a `vmap` mapping and an inspected unmapped
guard page. Sources are its last eight bytes (offset 4,088) or the guard's
first bytes. A worker bound to CPU 1 before first wake-up compares literal
memory `CMOVNZ` with explicit `TEST; JZ; MOV`, using 32/64-bit operands,
false/true predicates and mapped/unmapped sources. Two contexts × two
widths × two forms × two mappings × two predicates × 32 trials = 1,024 cases.
Half execute directly under preemption disable; half run in actual 500 µs
pinned hard-timer callbacks. Assembly prevents compiler if-conversion of
the branch control. No selected-source read occurs in C outside the protected
instruction; C only initializes and checks the allocated page.

Each operation starts with a nonzero upper destination half. Source values
alternate between a different value and that same full destination value.
Native exception-table recovery sets status=1 and otherwise preserves the
destination. A stock `page_fault_kernel` observer filters the active CPU-1
probe and selected address, recording the error code before fixup. Every
case checks the full 64-bit destination, source storage, all 511 other page
words and before/after context. Timers and the worker are joined; the observer
is unregistered/synchronized before the mapping/page are released. No kernel
entry path changed.

Result: **1,024 cases / 512 actual hard interrupts**, guest exit zero;
expected-result failures, guard changes, context errors and timeouts are zero.
Each row below aggregates both widths and contexts: 128 cases per form.

| Source / predicate | Memory CMOVNZ | Branch around MOV |
|---|---|---|
| Mapped / false | No fault; low destination retained | No fault; full destination retained |
| Mapped / true | Copies source, no fault | Copies source, no fault |
| Unmapped / false | 128 recovered read faults | 128 skipped loads, no fault |
| Unmapped / true | 128 recovered read faults | 128 recovered read faults |

All **384 faults** have exactly one matching tracepoint record: hardware
error code 0, supervisor non-present read, at the selected guard address.
Every faulting instruction retains the full original destination, including
its nonzero upper half. There are 640 nonfaulting completions. The false
branch cases establish absence of a matching architectural fault, rather
than a claim about speculative cache activity.

The operand width matters even with a false predicate:

| Successful mapped false case, 64 per form/width | Final destination |
|---|---|
| 32-bit CMOVNZ | Original low 32 bits, upper 32 bits zero |
| 32-bit branch/MOV | Full original 64-bit value |
| 64-bit CMOVNZ | Full original 64-bit value |
| 64-bit branch/MOV | Full original 64-bit value |

Thus all 64 successful false 32-bit CMOV cases change the full destination.
Taken 32-bit operations also zero-extend their source. Half of the 128 taken,
mapped 64-bit cases have a source equal to the initial destination and leave
its value unchanged despite completing the operation. In total 256 cases
change the destination. Source storage and all guards remain unchanged.
Value equality alone does not classify success, fault or predicate selection.

All scopes/callbacks run on CPU 1 and preserve IRQ/preemption/hardirq and
page-fault-disable state. Tasks have preemption count 1 and IRQs enabled;
callbacks have hardirq mask 65,536, IRQs disabled and preemption counts
65,537 (282) or 65,538 (230). Page-fault-disable counts are zero throughout.
There are no build warning/error, guest BUG/WARNING or clock-watchdog records.

Operation medians (ns) include clocks, probe bookkeeping and, on faults,
the tracepoint observer and exception recovery:

| Faulting form / width | Task | Hard timer |
|---|---:|---:|
| CMOV / 32 bits | 500 | 890 |
| CMOV / 64 bits | 490 | 880 |
| Branch/MOV / 32 bits | 515 | 915 |
| Branch/MOV / 64 bits | 500 | 880 |

Nonfaulting group medians span 30–60 ns; faults span 480–86,450 ns, with the
large outlier retained. Timer waits have median 526.250 µs, range
513.610–567.680 µs, including the requested 500 µs. These guest-clock timings
are neither isolated instruction cycles nor compiled entry costs.

What it teaches: the predicate selects a destination value after the memory
source access; it is not permission to skip that access. The
[Intel CMOV reference, page 287](https://cdrdv2-public.intel.com/812383/253666-sdm-vol-2a.pdf#page=287)
specifies unconditional source loading and upper-half clearing on the false
32-bit path in 64-bit mode. The
[image-revision default exception fixup](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/mm/extable.c)
redirects the saved instruction pointer; the native continuation defines its
status without writing the destination. The measurements distinguish both
successful destination-width effects and fault recovery.
[Lesson](../../../../../archive/lessons/cmov-predicate-versus-source-and-upper-bits.md).

This is a native instruction-semantics control. No compiler lowering,
verifier/JIT, BPF program or compiled component ran; no product/kernel path
changed and no WK admission gain is claimed. No speculative side channel,
MMIO read, user-memory permission, NMI, concurrent writer or reclamation was
tested. The page remains allocated throughout.

Identity: native Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, built
2026-10-03 23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42; guest `AuthenticAMD`, AMD
EPYC 7R12; QEMU 8.2.2 (Ubuntu package), KVM, host CPU, four vCPUs. Module
GCC 13.3.0 uses frozen `b809cfaaf37b` headers plus image-generated headers;
BusyBox 1.36.1 carries it, with `log_buf_len=1M`. Existing image/build tools
at `.build/kvm-test-kernel-x86_64/` were read in place; no canonical IR/BTF/image
was copied. Retained disassembly confirms 32/64-bit memory CMOVNE and the
separate JE-guarded memory MOV paths; CMOVNE and CMOVNZ name the same opcode.

Raw analyzed here: `results/px3-cmov-predicate-effects-20261010-01/`
retains **11 compressed files**: unchanged console, kernel/CPU archive, native
module/disassembly, build log, frozen headers, config/compiler headers,
commands and summary. The original archive passes its full gzip checksum;
no recovery, guest rerun or log loss occurred. All 1,026 kernel setup/case/result
records match their extracted fields. Adjacent [measurements.csv](measurements.csv)
commits **1,028 rows / 221,719 bytes**, including every case, setup/result and
CPU/exit. This README analyzes that raw directory; raw remains compressed.

Reproduce: `python3 experiments/proto/archive/native-abi/cmov-predicate-effects/run.py --out
results/px3-cmov-predicate-effects-<unique-run>`; `--extract-only` analyzes
existing raw without another guest. No whole-image batch ran.
