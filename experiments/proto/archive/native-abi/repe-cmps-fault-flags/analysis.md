# REPE comparison flags at real page faults

**Question.** After successful comparisons followed by a page fault, does
`REPE CMPSQ` report its initial arithmetic flags or the last comparison's
flags? What pointer/count state and fault address accompany that result?

**Setup.** A native module maps two separate writable pages and verifies
unmapped guards above/below both. Sixteen trials per layout run ten modes in
both directions, in a CPU-1 preemption-disabled task with IRQs enabled and a
pinned 500-microsecond hard timer with IRQs disabled. All mapped comparison
pairs are equal except deliberately chosen first/third mismatches. Both
entire pages are checked for unexpected writes after every call.

`TEST` clears OF; `SAHF` seeds CF/PF/AF/ZF/SF without changing IF. Alternate
trials seed arithmetic mask `0x95` (CF/PF/AF/SF set, ZF/OF clear) or `0x40`
(ZF set, other arithmetic flags clear). Both differ from equal-comparison
flags `0x44`. The assembly captures armed flags, executes one `REPE CMPSQ`,
and captures returned flags. Its default exception continuation uses only
MOV/JMP/PUSH/POP, preserving arithmetic flags. The backward window sets DF
and clears it before returning to C. The actual `page_fault_kernel` observer
records the fault address, read/write code, saved flags and RSI/RDI/RCX; it
never handles the fault. Timer, worker and observer are joined before storage
release. The guest confirms long-mode SAHF support.

GCC 13.3.0 builds with frozen `b809cfaaf37b` headers. The existing image is
read in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC with GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2 uses
real KVM, host CPU, four vCPUs and 512 MiB. Guest identity is AuthenticAMD,
AMD EPYC 7R12. No BPF compiler, verifier admission or BPF JIT entry ran.

**Initial failure.** Run `01` asserted that fault flags would match initial
flags, following the [Intel REP reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=553)
(September 2016, p. 4-551). The first partial source fault instead saved and
returned `0x44`, despite armed `0x95`. RSI/RDI had advanced 16 bytes and
RCX=2; memory and context checks passed. Two module initializations each
stopped after 49 cases with one failed flag assertion, no timers, and 130
completed comparisons. The guest exited 1. Its 98 retained cases, original
error and CPU-2 clock-watchdog notice remain in the CSV; `initial-probe.c.gz`
retains the executed source. BusyBox's documented
[failed-init fallback](../../../../../archive/lessons/busybox-insmod-retries-failed-module-init.md)
explains the two initializations; syscall identities were not traced here.

Run `02` keeps the same instructions and fixtures, checks the known normal
completion flags, and records fault flags without assuming initial-state
restoration. It requires fault-frame and returned flags to agree and counts
initial/equal/other outcomes separately. This changes the diagnostic
expectation, not the machine operation, kernel or verifier.

**Measured result.** The final run retains all 640 cases / 320 actual hard
timers: 384 page faults, 256 normal completions, 896 completed comparisons,
zero pointer/count/memory/context errors or timeouts. Each mode has 64 cases.
Arithmetic values below use mask `0x8d5` (CF/PF/AF/ZF/SF/OF).

| Mode | Requested / completed / remaining words | Returned arithmetic flags | Fault observed |
|---|---|---|---|
| 0: four equal mapped pairs | 4 / 4 / 0 | `0x44` | None |
| 1: first mapped pair differs by one | 4 / 1 / 3 | `0x00` | None |
| 2: third mapped pair differs by one | 4 / 3 / 1 | `0x00` | None |
| 3: source guard after two equal pairs | 4 / 2 / 2 | `0x44` | Source |
| 4: destination guard after two equal pairs | 4 / 2 / 2 | `0x44` | Destination |
| 5: both guards after two equal pairs | 4 / 2 / 2 | `0x44` | Destination |
| 6: zero count, both initially unmapped | 0 / 0 / 0 | Initial `0x95` / `0x40` | None |
| 7: source initially unmapped | 1 / 0 / 1 | Initial `0x95` / `0x40` | Source |
| 8: destination initially unmapped | 1 / 0 / 1 | Initial `0x95` / `0x40` | Destination |
| 9: both initially unmapped | 1 / 0 / 1 | Initial `0x95` / `0x40` | Destination |

All 192 partial faults retain the last equal-comparison flags, distinct from
the initial flags in every trial. All 192 immediate faults retain initial
flags. Their real fault frames agree with the continuations. In all partial
cases RSI/RDI advance +16 forward or -16 backward and RCX remains 2. Both
pages remain unchanged. Every fault is a supervisor nonpresent **read**
(code 0), including destination faults. All 128 both-invalid cases select the
destination guard, unlike the measured source choice in the
[REP MOVSQ control](../rep-movs-fault-side/analysis.md). Neither experiment
establishes universal processor fault priority.

All calls remain on CPU 1, with page-fault-disable count zero. Task preempt
count is 1; timer counts are 65,537 (175 calls) / 65,538 (145), with
`in_hardirq()`=65,536. Every before/after context matches. Saved DF matches
direction, saved IF matches task/timer context, live handler DF is clear and
IRQs are disabled. Returned DF matches direction before cleanup clears it.

Operation medians in ns (task forward/backward, timer forward/backward) are
50/85/70/120 for mapped exhaustion, 470/615/890/1,030 for partial source
faults, and 40/80/40/80 for zero count. Clock reads, bookkeeping and stock
fault handling are included; backward also sets/clears DF. These are not
instruction cycle costs or native/BPF comparisons. The 78,930 ns maximum is
retained. Timer-wait median is 526,985 ns (513,650–569,270), including the
programmed 500,000 ns. Final build/guest logs have no compiler/objtool warning,
BUG/WARNING or clock-watchdog notice. Both original archives pass full gzip
checksums without recovery. Independent Python subtraction/flag analysis
matches every retained register result and four-word snapshot, and all 744
raw setup/case/result records match the CSV field-for-field across both runs.

**What it teaches.** Pointer/count progress and arithmetic flags need separate
fault contracts. This AMD/KVM measurement contradicts applying the cited Intel
initial-flag-restoration description to this setup. The cause is unresolved:
no bare-metal AMD, Intel hardware or host-KVM fault-path investigation was
performed. Do not substitute a manual-derived answer for the saved evidence
or infer one repeated instruction's fault side from another. The
[default Linux fixup](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/mm/extable.c#L33)
redirects IP without restoring flags/progress for this entry. Typed bounds,
source exception conventions and platform semantics remain compiler
obligations. Resumption after remapping, REPNE/SCAS, nonzero initial OF,
other sizes, overlap, MMIO, MCE, NMI and other machines remain unmeasured.

**Evidence.** [CSV](measurements.csv): 750 data rows / 232,171 bytes, including
both failed initializations and the complete final run. This analysis cites
`results/px3-repe-cmps-fault-flags-20261010-01/` and
`results/px3-repe-cmps-fault-flags-20261010-02/`: compressed consoles,
complete guest archives, build logs, modules/disassemblies, frozen headers,
config/compiler facts, commands and audit summaries remain retained.
Canonical IR, BTF and images were neither copied nor changed. No whole-image
batch ran. [Lesson](../../../../../archive/lessons/repe-cmps-guest-fault-state.md).

```sh
python3 experiments/proto/archive/native-abi/repe-cmps-fault-flags/run.py \
  --out results/px3-repe-cmps-fault-flags-<new-run>
```
