# WRMSR parent-register bits and MSR-value bits have different contracts

The [native WRMSR prototype](../../experiments/proto/wrmsr-width-vendor/README.md)
ran two sequential KVM guests on AMD hardware, one advertising AMD and the
other Intel. Its analysis cites
`results/px3-wrmsr-width-vendor-amd-20261010-01/` and
`results/px3-wrmsr-width-vendor-intel-20261010-01/`; the adjacent
[266-row CSV](../../experiments/proto/wrmsr-width-vendor/measurements.csv)
retains all 256 calls, including 128 hard timers, and both watchdog notices.

Adding arbitrary nonzero bits to RAX/RDX's upper halves changed none of the
64 paired outcomes per guest. Those bits are outside the EDX:EAX value.
Putting nonzero bits into EDX's low half instead changed the upper half of
the actual MSR value. The AMD-vendor guest accepted all 64 such writes and
discarded those bits. The Intel-vendor guest returned `-EIO` in all 64 and
left the baseline MSR unchanged. Full attempted RAX/RDX values survived
both success and recovery; every original MSR, flag and context was restored.
The safe Linux exception handler ran, with no replacement handler or verifier.

The [Intel WRMSR reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2c-manual.pdf#page=574)
specifies EDX:EAX consumption and ignored upper parent-register halves.
Frozen Linux `b809cfaaf37b:arch/x86/kvm/x86.c`, retained in both raw archives,
explicitly distinguishes Intel-compatible TSC_AUX reserved-bit rejection
from the other guest-vendor truncation path. This agrees with the measured
profiles but does not identify the host's exact KVM source or establish
behavior on physical Intel processors. Advertising another vendor also
changed guest initialization diagnostics: the Intel-vendor profile reports
unsupported PMU and intel_pstate CPU models in its retained raw log.

For instruction lifting, reconstruct the full 64-bit MSR value from the
low halves of both inputs. Truncating it to a 32-bit TSC_AUX label before
WRMSR would erase the observed Intel-vendor failure and alter state. Keep
the source's CPU contract and exception-table recovery, including status;
an AMD-host success is insufficient evidence for a vendor-independent
narrowing. This follows [design.md](../design.md)'s source-semantics
requirement and adds no verifier rule. No BPF admission, migration, NMI
protocol or standalone instruction-cost comparison was tested.
