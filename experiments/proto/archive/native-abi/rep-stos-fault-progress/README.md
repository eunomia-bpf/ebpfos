# REP store progress at a real page fault

**Question.** When one repeated store faults after completing some iterations,
what memory effects and restart registers must compiled code preserve? Does a
zero remaining count touch an unmapped destination?

**Setup.** `probe.c` is a native Linux module, built with GCC 13.3.0 against
frozen `b809cfaaf37b` headers and run on the existing test image in place.
Linux reports `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`, built
2026-10-03 23:25:12 UTC, with GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2 uses real
KVM, `-cpu host`, four vCPUs and 512 MiB; the guest reports AuthenticAMD,
AMD EPYC 7R12. This is native machine-operation evidence, with no BPF
compiler, verifier admission or BPF JIT execution.

The module maps one writable 4,096-byte page and inspects the actual page
entries to establish that both the preceding word and following page are
unmapped. A worker bound to CPU 1 before startup runs each case directly
with preemption disabled and IRQs enabled, then from a pinned 500-microsecond
hard timer with IRQs disabled. Each context tests forward (DF=0) and backward
(DF=1) `REP STOSQ`, four modes and 32 trials. Every trial initializes the page
to a guard pattern and varies the stored value. A default Linux exception-table
entry redirects faults to a continuation that sets software status only.
The `page_fault_kernel` observer records the actual fault address, error code,
RDI, RCX, RAX, saved flags and current execution context. It never handles the
fault. The assembly captures returned DF and clears it before any C call on
the backward path. Timer cancellation, worker joining and tracepoint removal
precede releasing observation storage and the mapping.

**Result.** Run `02` retained all 512 cases / 256 actual hard timers. There
were 256 normal completions, 256 page faults, 768 completed word stores and
zero mismatches, guard errors, timeouts or context errors. Offsets below are
bytes relative to the mapped page. Each row represents 64 cases per direction
(32 task and 32 interrupt calls).

| Mode | Initial count | Forward RDI: input → output | Backward RDI: input → output | Remaining RCX | Words changed | Fault |
|---|---:|---|---|---:|---:|---|
| Full mapped store | 4 | 64 → 96 | 88 → 56 | 0 | 4 | No |
| Two words then guard | 4 | 4,080 → 4,096 | 8 → -8 | 2 | 2 | Yes |
| Zero count at guard | 0 | 4,096 → 4,096 | -8 → -8 | 0 | 0 | No |
| First word at guard | 1 | 4,096 → 4,096 | -8 → -8 | 1 | 0 | Yes |

Every fault recorded hardware error code 2 (supervisor, nonpresent, write).
Its frame's RCX/RDI matched the values returned by the continuation; frame
and returned RAX retained the fill value. All 128 partial cases retained
exactly the two completed stores, with the other 510 mapped words unchanged.
The 128 zero-count cases neither changed memory nor entered the page-fault
observer. Every trial checked all 512 mapped words; the CSV also retains four
representative words, input/output registers, status and timings for each case.

All calls stayed on CPU 1. Task preempt count was 1. Hard-timer preempt counts
were 65,537 (141 calls) or 65,538 (115 calls), with `in_hardirq()` = 65,536;
each before/after context matched. Page-fault disabling remained zero. The
fault handler ran with live DF clear and IRQs disabled, while the saved frame
retained the store's DF and interrupted IF (task 1, timer 0). Returned DF
matched the chosen direction and ambient DF was clear after cleanup.

Elapsed-time medians in nanoseconds include clock reads, observation and,
when faulting, the stock handler/tracepoint/fixup. They are not instruction
cycle costs or a native/BPF comparison. The backward path also includes
setting and clearing DF.

| Context/direction | Full mapped | Partial fault | Zero count | Immediate fault |
|---|---:|---:|---:|---:|
| Task / forward | 40 | 500 | 40 | 500 |
| Task / backward | 80 | 600 | 80 | 600 |
| Hard timer / forward | 60 | 890 | 40 | 880 |
| Hard timer / backward | 100 | 955 | 80 | 950 |

The largest operation sample was 74,650 ns, retained in the CSV. Timer-wait
median was 528,495 ns (515,390–573,700 ns), including the programmed 500,000 ns.
The complete run had no compiler/objtool warning, guest BUG/WARNING or
clock-watchdog notice. Independent Python analysis reproduced each result by
walking the requested word stores until the next address left the page,
compared four-word snapshots, and matched all 514 raw setup/case/result
records field-for-field to the CSV. The original run-02 archive's complete
gzip checksum passed; no reconstruction was needed.

**Earlier transport failure.** Run `01` reported `PX3_EXIT=0`, but its serial
archive stopped before `LOGS_END`, with the exact
`[    2.469396] reboot: Power down` notice inside base64 output. Missing tail
bytes cannot be recovered by removing that notice. The original runner
returned zero and extracted only the exit row; a post-run audit rejected the
incomplete export. This run establishes no case totals. Its exit, exact
notice and audit error remain in the CSV, and `initial-run.py.gz` preserves
the original runner. The next run used unchanged module source, required an
end marker and delayed power-off one second after export. Both raw directories
remain retained; the pause is outside the measured operation. No data from
run `01` was silently promoted to the complete result.

**What it teaches.** A repeated instruction can fault after changing both
memory and its progress registers. A result containing only success/failure
loses completed work; resetting RDI/RCX would repeat it. A zero count has no
store even at the tested unmapped addresses. The
[Intel instruction reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=553)
(pp. 4-550–551; STOSQ pp. 4-648–650) describes count-controlled execution,
progress at interruption and eight-byte directional advancement. The native
AMD measurements agree for these cases. The stock
[default exception handler](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/mm/extable.c#L33)
redirects IP without changing these progress registers for this entry type.
This does not authorize an unchecked memory extent or turn an unmapped
address into a verifier-typed pointer. It supplies concrete behavior for a
future typed machine-operation contract. Resuming the instruction after
remapping, overlapping memory, other element/address sizes, unaligned
cross-page elements, MMIO, NMI and other architectures remain unmeasured.

**Evidence and reproduction.** The committed [CSV](measurements.csv) is
519 data rows / 159,963 bytes. Raw paths are
`results/px3-rep-stos-fault-progress-20261010-01/` (incomplete export) and
`results/px3-rep-stos-fault-progress-20261010-02/` (complete measurements).
Compressed console, build log, frozen header source, module/disassembly,
config/compiler facts, commands and audit metadata are retained. Canonical IR,
BTF and images were neither copied nor modified. No whole-image batch ran.

```sh
python3 experiments/proto/archive/native-abi/rep-stos-fault-progress/run.py \
  --out results/px3-rep-stos-fault-progress-<new-run>
```

Lessons: [REP restart registers](../../../../../archive/lessons/rep-fault-register-progress.md)
and [serial power-off tail loss](../../../../../archive/lessons/serial-poweroff-tail-loss.md).
