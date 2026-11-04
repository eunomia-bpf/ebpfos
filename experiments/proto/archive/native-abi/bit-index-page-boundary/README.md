# Bit indices select memory beyond the named operand

Question: does a 64-bit memory bit instruction use only the named eight-byte
operand, or can its register index select neighboring storage and fault on
an unmapped page? How does that differ from register BT?

Setup: one native module in the existing four-vCPU, 512 MiB KVM guest.
A single allocated page has a writable `vmap` mapping followed by its reserved,
unmapped guard page. Page-table inspection confirms the base operand is
present/writable and the guard absent. The named operand is the page's last
word, offset 4,088 in a 4,096-byte page. Its previous word differs at bits
0 and 63; both patterns alternate by trial to exercise old-bit results 0/1.
All other 510 words contain a guard pattern.

A worker bound to CPU 1 before first wake-up runs register `BTQ`, memory
`BTQ` and unlocked memory `BTSQ`, each with register indices **-64, -1, 0,
63, 64 and 127**. Six indices × three forms × two contexts × 16 trials yield
576 cases. Half execute directly with preemption disabled, half in actual
500 µs pinned hard-timer callbacks. Memory forms have native exception-table
fixups: failure sets status 1 and result 2. Result 2 is an explicit software
sentinel, **not the architectural carry flag after a fault**. Normal execution
captures CF, the previous/base words and all guards. The memory clobber
covers the neighboring word selected beyond the C operand spelling.

A stock `page_fault_kernel` tracepoint observer, restricted to the active
CPU-1 probe and guard address, records fault address and hardware error code
before fixup. Timer cancellation joins each callback before storage reuse;
init joins the worker, unregisters/synchronizes the observer and frees the
mapping/page before module removal. No entry path or kernel code changed.

Result: **576 cases / 288 actual hard interrupts**, guest exit zero;
expected-result failures, guards, context errors and timeouts are zero.
Each table row aggregates both contexts: 32 cases per form/index.

| Bit index | Register BTQ | Memory BTQ | Unlocked memory BTSQ |
|---|---|---|---|
| -64 | Base input bit 0 | Previous word bit 0 | Returns previous bit 0, sets it |
| -1 | Base input bit 63 | Previous word bit 63 | Returns previous bit 63, sets it |
| 0 | Base input bit 0 | Base word bit 0 | Returns base bit 0, sets it |
| 63 | Base input bit 63 | Base word bit 63 | Returns base bit 63, sets it |
| 64 | Base input bit 0 | Unmapped next word: read fault | Unmapped next word: write fault |
| 127 | Base input bit 63 | Unmapped next word: read fault | Unmapped next word: write fault |

There are **448 successful bit results and 128 recovered faults**. All 64
memory-BT faults have hardware error code 0 (supervisor non-present read);
all 64 BTS faults have code 2 (supervisor non-present write). Each has exactly
one observed fault at base+8, inside the guard. None of the other cases has a
matching fault. Register BT never faults and leaves mapped storage unchanged.

All 64 negative-index BTS cases select the preceding word and leave the
named base word unchanged: 32 visibly change it, while 32 start with that
bit set. Nonnegative mapped BTS cases similarly produce 32 visible base-word
changes. Thus 64 cases change storage; faulting cases leave both observed
mapped words unchanged. Successful CF values match the selected pre-operation
bit, including the 64 negative memory-BT cases whose bit differs from the
register-input bit. Every case preserves all other 510 guard words.

Every scope/callback runs on CPU 1 and preserves its before/after IRQ,
preemption, hardirq and page-fault-disable state. Task scopes have preemption
count 1 and IRQs enabled; all 288 callbacks have hardirq mask 65,536, IRQs
disabled and preemption counts 65,537 (150) or 65,538 (138). Page-fault-disable
counts are zero in both contexts; IRQ disable does not prevent these
synchronous faults from entering the fixup path.

Measured operation medians (ns), including clocks, active-probe bookkeeping
and, on faults, the tracepoint observer and exception recovery:

| Form/outcome | Task | Hard timer |
|---|---:|---:|
| Register BT | 30 | 30 |
| Mapped memory BT | 30 | 40 |
| Faulting memory BT | 450 | 830 |
| Mapped memory BTS | 30 | 30 |
| Faulting memory BTS | 470 | 825 |

Fault observations span 450–3,380 ns. Timer waits have median 528.405 µs,
range 515.760–585.630 µs, including the requested 500 µs. These guest-clock
measurements are not isolated instruction cycles or compiled entry costs.
There are no build warning/error, guest BUG/WARNING or clock-watchdog records.

What it teaches: register index masking cannot be transferred to memory
bit-string operands. Bounds, pointer/field authority and exception recovery
must cover the address selected by the index, rather than only the original
base word. The [Intel BT/BTS reference](https://cdrdv2-public.intel.com/812383/253666-sdm-vol-2a.pdf#page=240)
distinguishes register modulo indexing from memory bit-string addressing.
Image-revision [Linux bitops](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/include/asm/bitops.h)
contains both unlocked and locked indexed forms; the native control studies
the unlocked instruction. The [default fixup](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/mm/extable.c)
redirects the saved instruction pointer; this fixture's continuation defines
its status/sentinel. [Lesson](../../../../../archive/lessons/bit-index-address-versus-base-operand.md).

This is an instruction-addressing diagnostic, not a legal-negative-index
claim about Linux bitmap APIs. The page stays allocated throughout; no
concurrent writer, atomicity, LOCK form, immediate-index assembler rewriting,
MMIO, NMI or page reclamation was tested. No compiler/verifier/JIT, BPF program
or compiled component ran. It supplies no WK admission gain or new rule.

Identity: native Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, built
2026-10-03 23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42; guest `AuthenticAMD`, AMD
EPYC 7R12; QEMU 8.2.2 (Ubuntu package), KVM, host CPU, four vCPUs. Module GCC
13.3.0 uses frozen `b809cfaaf37b` headers plus image-generated headers;
BusyBox 1.36.1 carries it, with `log_buf_len=1M`. The existing image/build tools
at `.build/kvm-test-kernel-x86_64/` were read in place; no canonical IR/BTF/image
was copied. Product and kernel paths are unchanged. Retained disassembly
confirms register-index BT/BTS with REX.W and no LOCK prefix.

Raw analyzed here: `results/px3-bit-index-page-boundary-20261010-01/`
retains **13 compressed files**, including the unchanged console, original
corrupt decoded archive, separately recovered archive, original decoder
error/recovery metadata, native module/disassembly, build log, frozen headers,
config/compiler headers, commands and summary. The exact
`[    1.290714] reboot: Power down` message entered encoded archive output.
The original archive reports `EOFError:Compressed file ended before the
end-of-stream marker was reached`; removing only that insertion produces a
separate archive whose complete gzip checksum passes. No guest rerun or
log loss occurred. [Existing transport lesson](../../../../../archive/lessons/interleaved-serial-records.md).

All 578 kernel setup/case/result records match the extracted fields.
Adjacent [measurements.csv](measurements.csv) commits **583 rows / 112,986
bytes**: all 576 cases, setup/result, CPU/exit, exact transport notice,
recovery and original error. This README analyzes the raw directory; raw
remains compressed.

Reproduce: `python3 experiments/proto/archive/native-abi/bit-index-page-boundary/run.py --out
results/px3-bit-index-page-boundary-<unique-run>`; `--extract-only` analyzes
existing raw without another guest. No whole-image batch ran.
