# Interrupt C entry used a different direction flag from its saved frame

The flags saved for return were not the flags under which the interrupt's
C code executed. Treating that frame as the active context would reverse
string-operation direction in the measured set-DF entries.

## What happened

On 2026-10-10, the [native DF entry control](../../experiments/proto/archive/native-abi/interrupt-direction-flag/analysis.md)
completed three four-vCPU KVM runs of 128 actual hard timer interrupts each.
In each run, sixty-four
clear-mode callers had DF clear before interruption, in the saved frame,
in the C callback and after return. All 64 set-mode callers instead had DF
set before interruption and in the saved frame, clear in the C callback,
and set again after return.

Every callback's REP MOVSB copied all 16 expected bytes forward, advancing
both pointers by +16 and exhausting the count without guard changes.
All 6,144 copied bytes across the three runs match. The assembly caller explicitly cleared DF
before returning to C. Actual hardirq state, CPU pinning, IRQ/preemption
restoration and timeouts passed; guest exit was zero. No kernel entry path
was replaced, and no C call ran while the caller's DF was set. The final
fixture separates its clear/set assembly windows to avoid the earlier
objtool redundant-CLD diagnostics; both original sources and warnings remain.
[Checker finding](objtool-redundant-cld-in-controls.md).

## Root cause

The image's IDT-entry macro executes CLD before invoking C. Its interrupt
return restores the saved caller flags. Source inspection explains why the
active C state differs from the saved return frame while the caller's
set DF survives the interrupt.
[Image-revision entry code](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/entry/entry_64.S).
The control observes flags and copy effects at the boundaries; it does not
trace the individual instruction responsible for normalization or return.

## Options and trade-offs

Deriving REP direction from the saved frame would predict backward copying
in all 64 set-mode callbacks, contrary to the observed forward copies.
Dropping normalization could violate the C ABI; clearing the saved frame
would change the caller's resumed direction. Preserving the source's active
flag operations and distinct return frame retains both behaviors at the
cost of compiling the actual entry closure. Testing only clear-DF callers
would not distinguish those incorrect transformations. This control needs
no new verifier semantics, runtime permission rule or entry trampoline.

## Decision and rule location

Preserve entry normalization separately from the state saved for return;
lower string operations using their actual active direction state.
[Design P4/P7/P8](../../docs/design.md) owns faithful machine operations and entry
contexts. No product rule, compiler pass, verifier change or kernel path
was introduced. This native kernel-to-hardirq result supplies no BPF
admission, syscall/NMI or nested-exception result, and no general proof
that all architectural flags are preserved.

Raw `results/px3-interrupt-direction-flag-20261010-01/`,
`results/px3-interrupt-direction-flag-20261010-02/` and
`results/px3-interrupt-direction-flag-20261010-03/` remain compressed.
The linked README analyzes all three and adjacent [404-row CSV](../../experiments/proto/archive/native-abi/interrupt-direction-flag/measurements.csv)
retains every flag/copy observation, verdict, timing and earlier build
warning. Exact shutdown insertion removal recovered separate first/second
archives with full passing gzip checksums; original consoles/errors and
recovery metadata remain. The final original archive passes its checksum
without recovery. Subsequent boots tested source changes, rather than
repeating parsing recovery. Native Linux #63, GCC 13.3.0, QEMU 8.2.2 / AMD
EPYC 7R12. Wait timing includes the requested timer, not isolated entry latency.

## Notice it early

Interrupt both clear-DF and set-DF assembly windows, record current and
saved-frame flags separately, and measure the actual string pointer
movement. Restore the C-required flag state inside the assembly window,
even on failed delivery, and join callbacks before freeing test storage.

## Related lessons

- [Machine flags and atomicity](machine-flags-and-atomicity.md).
- [Hard-interrupt FPU ownership](hardirq-simd-inherits-fpu-ownership.md).
- [Shared serial records were interrupted](interleaved-serial-records.md).
