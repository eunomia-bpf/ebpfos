# The selected self-IPI method did not construct an NMI request

An interrupt API's vector name does not establish its delivery mode. A completed request and intact task values can hide a fixture that delivered no NMI, while an internal header can expose a wrapper that the configured module cannot link.

## What happened

The 2026-10-10 [e6b47f92](https://github.com/eunomia-bpf/ebpfos/commit/e6b47f92) commit preserves the failed setups and corrected control.

The first [NMI private-stack control](../../experiments/proto/archive/native-abi/private-stack-nmi/analysis.md)
called `__apic_send_IPI_self(NMI_VECTOR)` with task IRQs disabled. Its Linux
KVM guest selected physical x2APIC routing. All 256 native attempts timed
out; zero NMI callbacks ran, despite all native task calls completing with
intact values. This was a failed delivery setup, not BPF execution or a
verifier rejection.

The selected [x2APIC driver](../../kernel/arch/x86/kernel/apic/x2apic_phys.c)
implements `send_IPI_self` by writing the vector to `APIC_SELF_IPI`. Its
CPU-addressed `send_IPI` instead constructs the ICR request through the
destination helper. Passing the named NMI vector to the self method did not
establish NMI delivery in this configuration. The final probe uses
`apic->send_IPI(smp_processor_id(), NMI_VECTOR)` and observes all 768 requested
NMIs in real NMI context, including 256 with the same native control.

An intermediate attempt to use `__apic_send_IPI` fails module modpost before
KVM: `__SCT__apic_call_send_IPI` and `__SCK__apic_call_send_IPI` are undefined
for this configured module build. The `apic` driver object is exported and
its direct interface works. Internal header availability did not establish
module linkage. The first run also supplied an unrecognized `nmi_watchdog=0`
option; that option was removed, and the image has no hard-lockup detector.

Evidence: `results/px3-private-stack-nmi-20261010-01/` retains the failed
native delivery run; `results/px3-private-stack-nmi-20261010-02/` retains
the two-symbol modpost failure; `results/px3-private-stack-nmi-20261010-03/`
retains the corrected native/BPF controls. All are analyzed by the prototype
README with its neighboring [18-record CSV](../../experiments/proto/archive/native-abi/private-stack-nmi/measurements.csv).
Guest Linux `7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0 / GNU ld 2.42,
build #63, 2026-10-03 23:25:12 UTC; QEMU 8.2.2 with KVM. The intermediate
build has no guest execution claim. Raw remains retained.

## Root cause

The selected physical x2APIC self method writes the vector to SELF_IPI; the CPU-addressed path builds the ICR request. The [selected driver source](../../kernel/arch/x86/kernel/apic/x2apic_phys.c) and actual zero-versus-768 handler observations distinguish those paths for this image. The wrapper link failure is a separate configured-module export constraint: header availability did not export its two static-call symbols. No stock verifier rejection or private-stack result follows from either failed setup.

## Options and trade-offs

The self interface is concise but supplies no measured NMI delivery in this configuration. The CPU-addressed internal wrapper expresses the intended request but cannot link in this module build. Using the exported APIC driver interface keeps the actual selected routing semantics and permits this bounded diagnostic; it is experiment code, with no native import proposed for the end-state kernel. Changing the image or exporting a wrapper would take more effort and change the experiment scope. Neither request-path duration nor NMI latency is isolated here. [Design P1/P4/P7/P8](../../docs/design.md) still requires compiled machine entry and faithful instruction/request semantics; this fixture repair proves neither product lowering nor general APIC-driver behavior.

## Decision and rule location

The [prototype](../../experiments/proto/archive/native-abi/private-stack-nmi/analysis.md) owns the corrected CPU-addressed request and three-run evidence. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest execution/failure reporting; no product check or new policy is introduced. The unrecognized watchdog option and pre-KVM modpost failure remain recorded rather than silently removed from the experiment's history.

## Notice it early

Inspect the selected driver's emitted request, then observe the native handler's real context before attributing missed compiled work to BPF. Test module linkage independently of source-header inclusion. Keep requested attempts, timeouts, delivered interrupts and inner body calls distinct; only the corrected run supports a nested-work comparison. The [18-record CSV](../../experiments/proto/archive/native-abi/private-stack-nmi/measurements.csv) separates the failed guest, failed module build and successful final control.

## Related lessons

[Same-program NMI suppression](private-stack-nmi-work-suppression.md), [private kernel-call module thunk](private-kernel-call-module-thunk.md), [interrupt component context](../../docs/dev/lessons/execution-context.md), [GS ownership at NMI entry](gs-and-nmi-entry-state.md#nmi-interrupted-gs-owner).
