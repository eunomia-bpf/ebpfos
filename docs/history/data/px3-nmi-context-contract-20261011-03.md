# px3-nmi-context-contract-20261011-03: NMI entry control

Raw `results/px3-nmi-context-contract-20261011-03/` is analyzed with the [producer report](../../../experiments/proto/archive/native-abi/nmi-context-contract/analysis.md). The [measurements](px3-nmi-context-contract-20261011-03.measurements.csv) retain this attempt's outcomes and per-CPU/mode observations. Real KVM executes both native and compiled bodies under actual APIC NMI delivery, with matching local work and no observed body/context errors. The controller exits unsuccessfully because its expected sleepable raw-program load rejection is wrong: loading succeeds. The separate non-sleepable user-copy helper rejects. Neither eligibility control executes. This attempt is not a successful overall test.

The completed attempts use Clang 18.1.3/BPF v3, the existing Linux 7.1.8 #63 image built with GCC 13.3.0, and QEMU 8.2.2 with KVM and four vCPUs. Frozen native module headers match the recorded b809cfaaf37b source rather than today's changing checkout. Canonical inputs and images are read in place. Native/compiled timings include APIC delivery, waiting and bookkeeping; they do not isolate entry/body cost or establish a hard latency bound.

The carrier serializes requests, holds RCU and disables IRQs/preemption around entry. The body does bounded local work without acquiring the held carrier mutex. There is no outer active BPF instance, so this cannot settle the earlier same-program work-suppression result. NMI nesting, arbitrary interrupted locks/callees and full compiled entry/return remain open. Program load and entry attachment are separate obligations, as the [existing context lesson](../../lessons/execution-context.md) records. The conclusion still holds within these measured inputs; there is no whole-image or typed-pointer-store-extension coverage claim.

CSV extracts: [px3-nmi-context-contract-20261011-03.001.csv](px3-nmi-context-contract-20261011-03.001.csv), [px3-nmi-context-contract-20261011-03.measurements.csv](px3-nmi-context-contract-20261011-03.measurements.csv), [px3-nmi-context-contract-20261011-03.commands-and-audit.csv](px3-nmi-context-contract-20261011-03.commands-and-audit.csv).

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
