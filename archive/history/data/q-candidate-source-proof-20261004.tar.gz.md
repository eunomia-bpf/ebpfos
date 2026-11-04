# Descriptor encodings and remaining source requirements

Recorded from `results/q-candidate-source-proof-20261004.tar.gz`. The saved generated-header comment names the historical `opcode_koperation.py` producer. Its opcode manifest and candidate table already have explicit headings; the generic vocabulary failed to recognize the candidate heading. The [descriptor extract](q-candidate-source-proof-20261004.tar.gz.descriptors.csv) preserves recipe ABI/encoding fields separately from candidate source requirements and descriptor status.

The committed [Q experiment history](../2026-10-10-p-planner-kop-opcodes-rounds.md#status-opcode-candidate-source-proof-labels-2026-10-04) explains the reporting change: PUSHF, CLI, POPF, STI, scalar INVLPG and CR3 reload require additional source context rather than becoming ready from an MC encoding alone. IRQ operations require the corresponding saved-state protocol and initial-state fact; CR3 reload requires its recorded adjacent read-value relation. Other candidates retain semantic-proof requirements. A `ready` label here is a catalog classification, not a verifier verdict.

This artifact contains generated tables/header only, with no saved build invocation, native sequence execution, BPF object or KVM run. The existing history reports host generator checks and an unchanged live descriptor header; those checks were not rerun by this review. They supply no canonical compilation/admission or composed-function gain.

Current assessment: the source-versus-encoding distinction remains useful, as recorded by the [scalar/IRQ contract lesson](../../lessons/koperation-scalar-and-irq-token.md). Historical Python catalog generation and multi-instruction ABI recipes do not define today's product path, which requires faithful C++ lowering and single-instruction KOperations under [design](../../design.md). No current safety or execution claim follows from these data labels.

Original extracts: [q-candidate-source-proof-20261004.tar.gz.001.csv](q-candidate-source-proof-20261004.tar.gz.001.csv).

Storage, date and retirement status are in the [index](INDEX.md). Named supplements resolve the original reader hold; prior positional observations remain intact. No compiler or guest was run in this data review. Aged raw retires only after this analysis and all extracts are pushed.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
