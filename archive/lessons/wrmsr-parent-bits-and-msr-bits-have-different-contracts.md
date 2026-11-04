# WRMSR parent-register bits and MSR-value bits have different contracts

Ignoring unused parent-register bits does not justify truncating the MSR value
formed from EDX:EAX. Narrowing that value can erase a source fault and its status.

## What happened

On 2026-10-10 [943992fe1](https://github.com/eunomia-bpf/ebpfos/commit/943992fe17b9d3b53358b59e3aebdfdcce77e115)
published the two-profile controls. The [producer](../../experiments/proto/archive/native-abi/wrmsr-width-vendor/README.md)
retains GCC 13.3.0/GNU ld 2.42, native guest build #63, QEMU 8.2.2 and
host Linux 6.8.0-124-generic on AMD EPYC 7R12.

The [native WRMSR prototype](../../experiments/proto/archive/native-abi/wrmsr-width-vendor/README.md)
ran two sequential KVM guests on AMD hardware, one advertising AMD and the
other Intel. Its analysis cites
`results/px3-wrmsr-width-vendor-amd-20261010-01/` and
`results/px3-wrmsr-width-vendor-intel-20261010-01/`; the adjacent
[266-row CSV](../../experiments/proto/archive/native-abi/wrmsr-width-vendor/measurements.csv)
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
narrowing. This follows [design.md](../../docs/design.md)'s source-semantics
requirement and adds no verifier rule. No BPF admission, migration, NMI
protocol or standalone instruction-cost comparison was tested.

## Root cause

The instruction's two low 32-bit inputs form a full 64-bit value. Parent halves
outside those inputs are irrelevant to this write; reserved bits within the
value have the configured MSR/CPU contract. Frozen KVM source and the
[paired guest profiles](../../experiments/proto/archive/native-abi/wrmsr-width-vendor/README.md)
support the observed truncation/rejection distinction. Advertised guest vendor
changes do not turn this AMD host into a physical Intel execution control.

## Options and trade-offs

These lowering choices are inferred from the control. Combining low EAX/EDX
halves and preserving safe recovery retains source status/state, with configured
CPU and exception-type analysis effort. Ignoring upper parent bits is consistent
with the paired cases; ignoring EDX's contribution before the write erases the
Intel-profile failure. An unconditional 32-bit success model is simpler but
unfaithful. A source-compatible KOperation still needs its proof contract and
ordinary stock admission; this native run supplies neither. [Design P1/P3/P4/P8](../../docs/design.md)
preserves faults and source state without a budget change. Instrumented windows
include installation, reads, recovery and restoration, not isolated write cost.

## Decision and rule location

The existing [instruction/section design](../../docs/design.md) owns full operands and
recovery semantics. The [probe](../../experiments/proto/archive/native-abi/wrmsr-width-vendor/probe.c)
uses Linux's safe exception handler and restores original state. No product
vendor specialization or narrowed MSR lowering is established by this control.

## Notice it early

Vary ignored parent halves independently of upper value bits. Retain complete
attempted/result/restored values and status under each actual guest profile;
keep advertised vendor, model string and physical host separate. Retain watchdog
and initialization notices without assigning untraced timing causes.
[All calls and notices](../../experiments/proto/archive/native-abi/wrmsr-width-vendor/measurements.csv).

## Related lessons

[TSC_AUX label initialization](tsc-aux-label-needs-cpu-initialization-contract.md),
[safe MSR recovery](msr-safe-fault-status.md),
[narrow assembly inputs](narrow-asm-input-upper-register-bits.md).
