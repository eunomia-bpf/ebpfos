# px3-double-shift-count-domain-20261010-01

Recorded from `results/px3-double-shift-count-domain-20261010-01/`. Storage, age and raw availability are in the [inventory](INDEX.md).

This first attempt built a native kernel module that would measure CL-count SHLD/SHRD. Its source snapshot uses kernel `b809cfaaf37b` headers. The retained build log rejects the `else ...; break;` formatting under `-Werror=misleading-indentation` in each width branch. Compilation stopped before guest execution; there is no native instruction result, BPF load or KVM workload verdict for this attempt.

The linked observation extract preserves the command and complete relevant diagnostics. Moving each `break` onto its own line appears in the separately completed [second attempt](px3-double-shift-count-domain-20261010-02.md). Current assessment: this remains a failed host build, not a failed instruction control; its successful successor cannot retroactively supply execution to this raw run.

Earlier observation extracts: [px3-double-shift-count-domain-20261010-01.001.csv](px3-double-shift-count-domain-20261010-01.001.csv).

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.

Published related evidence: [double-shift-width-and-defined-count.md](../../lessons/double-shift-width-and-defined-count.md).

Published related evidence: [kbuild-misleading-switch-break.md](../../lessons/kbuild-misleading-switch-break.md).

Published related evidence: [measurements.csv](../../../experiments/proto/archive/native-abi/double-shift-count-domain/measurements.csv).
