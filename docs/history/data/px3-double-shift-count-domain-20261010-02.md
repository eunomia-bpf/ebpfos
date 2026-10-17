# px3-double-shift-count-domain-20261010-02

Recorded from `results/px3-double-shift-count-domain-20261010-02/`. Storage, age and raw availability are in the [inventory](INDEX.md).

The corrected native module runs CL-count SHLD/SHRD at widths 16, 32 and 64 in task and hard-timer contexts. It varies zero, one, width-related and masked alias counts, source/destination patterns and initially armed flags. The four-vCPU AMD EPYC/KVM guest runs diagnostic Linux 7.1.8 `b809cfaaf37b-dirty` #63, compiled with GCC 13.3.0. This is native instruction execution; no BPF translation or verifier admission ran.

The [case CSV](px3-double-shift-count-domain-20261010-02.cases.csv) retains full source/destination registers, armed and returned flags, defined-result masks, context observations and measured intervals from the nested guest kernel log. Defined cases agree with the source's two-register shift calculation, defined flag masks and unchanged source register. The complete workload result reports no failures. QEMU was terminated after log collection; its termination is distinct from that guest workload result.

Count masking comes before the operand-width test. For 16-bit operands a masked count equal to the width transfers the source into the destination and retains a defined carry, while larger masked counts leave destination and arithmetic flags undefined. Those larger-count samples have explicit unused expected-value placeholders and are observations only; they justify no portable value, flag or range promise. Multi-bit overflow and nonzero-count auxiliary carry are excluded from defined comparisons. Effective-zero 32-bit operations preserve arithmetic flags but clear the destination's upper half; 16/64-bit controls retain the complete destination. The source register is unchanged throughout the saved cases.

Current assessment: these bounded AMD/KVM controls inform faithful machine-operation lowering and reinforce the [masked-zero shift lesson](../../lessons/shift-zero-flags-versus-full-register.md). They do not establish another processor's undefined behavior, immediate-count forms, compiler correctness or a whole-kernel gain. The elapsed intervals include measurement overhead; task/timer context differences and the isolated additional preemption-count bit remain recorded without an inferred cause.

Earlier observation extracts: [px3-double-shift-count-domain-20261010-02.001.csv](px3-double-shift-count-domain-20261010-02.001.csv), [px3-double-shift-count-domain-20261010-02.002.csv](px3-double-shift-count-domain-20261010-02.002.csv), [px3-double-shift-count-domain-20261010-02.003.csv](px3-double-shift-count-domain-20261010-02.003.csv), [px3-double-shift-count-domain-20261010-02.004.csv](px3-double-shift-count-domain-20261010-02.004.csv).

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.

Published related evidence: [double-shift-width-and-defined-count.md](../../lessons/double-shift-width-and-defined-count.md).

Published related evidence: [kbuild-misleading-switch-break.md](../../lessons/kbuild-misleading-switch-break.md).

Published related evidence: [measurements.csv](../../../experiments/proto/archive/native-abi/double-shift-count-domain/measurements.csv).
