# The selected self-IPI method did not construct an NMI request

The first [NMI private-stack control](../../experiments/proto/private-stack-nmi/README.md)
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

Use the actual selected driver and observed handler context to assess an
interrupt request, rather than infer delivery from a vector's name or a
completed API call. This is fixture setup knowledge, not a new product check
or an architectural claim about every APIC driver.
[AGENTS.md](../../AGENTS.md) owns honest execution and failure reporting.

Evidence: `results/px3-private-stack-nmi-20261010-01/` retains the failed
native delivery run; `results/px3-private-stack-nmi-20261010-02/` retains
the two-symbol modpost failure; `results/px3-private-stack-nmi-20261010-03/`
retains the corrected native/BPF controls. All are analyzed by the prototype
README with its neighboring [18-record CSV](../../experiments/proto/private-stack-nmi/measurements.csv).
Guest Linux `7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0 / GNU ld 2.42,
build #63, 2026-10-03 23:25:12 UTC; QEMU 8.2.2 with KVM. The intermediate
build has no guest execution claim. Raw remains retained.
