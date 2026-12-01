# Complete compilation checkpoint before whole-image loads

Raw: `results/wk-20261011T052645Z/compiler-checkpoint/`; parent run: `results/wk-20261011T052645Z/`. [CSV extract](wk-20261011T052645Z-compiler-checkpoint.csv). `result.json.gz`, `compile-phase-cache-metrics.json.gz`, `compilation-only.jsonl.gz` and `control.py.gz` retain this host-only calculation. All actual per-function compiler diagnostics remain in the parent compressed records.

Every prepared function has a terminal independent compiler row: **16029/20,965 originals** and **276/403 auxiliaries** emitted; total 16305/21368. Original compilation versus `results/wk-20261011T020934Z` changes +451, with 451 gained and 0 lost. The CSV extracts every changed original by source name. Canonical source IR/source BTF are unchanged, but the actual guest image and derived BTF change from `2c01257669ea` to `02f034439126`; configuration and limits are unchanged. Multiple compiler artifacts also changed, so this has no single-rule attribution. Stock admission and closure remain pending; test entries never execute.

The saved setup/compile-phase cache clock is 2210.599456s, excluding later source authority, load preparation, KVM, reporting/audit/publication and retention. Original independent-input hashes match for 15729/20,965 functions. The actual cache-operation counts are extracted without presenting cold changed-input work as warmed single-rule timing. The scheduled comparison freezes the next descriptor-image baseline and all other compiler artifacts; it runs only after that full baseline is audited.

Normalized compiler causes rank by cause alone; the complete partition stays in raw. Dependency reach is a separate overlapping source-graph diagnosis, not a verifier verdict or predicted admission gain: 10984 compiled originals reach an uncompiled callee; 10743 reach an unavailable body/binding. The top 25 named blockers are in the CSV, full ranking in compressed raw. Fifteen leading counts match independent reverse-edge searches; all 5063 failed terminal stages match raw exits and normalized diagnostics. This observer makes zero new compiler/KVM calls and leaves parent rows untouched.

Observer calculation before table serialization/publication: 51.834000s, distinct from the parent's setup/compile clock. Compressed raw remains; no active load object, intermediate unit, canonical IR/BTF/image or other workstream's payload is copied or deleted. The [latest whole-image status](../../../experiments/wk-whole-kernel/STATUS.md) retains the completed admission/closure headline until a full named-subprogram audit finishes.

| Normalized compiler cause | Original functions | Owner |
|---|---:|---|
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2180 | SC |
| assembly: typed CPU/context storage binding required | 1625 | U |
| assembly: opcode=TRAP; typed invalid-opcode exception context and compiled Linux handler required | 292 | P |
| assembly: opcode=STAC; effect instruction requires its lowering: STAC | 143 | P |
| assembly: opcode=RDMSR; exception recovery required at offset 0: type/data 9, fixup section .text offset 2 | 89 | P |
| assembly: locked opcode=OR8mi; atomic memory update requires typed storage or instruction-result binding | 79 | U |
| codegen: unsupported argument ABI | 77 | V |
| assembly: opcode=CLI; effect instruction requires its lowering: CLI | 75 | P |
| assembly: opcode=CALL64pcrel32; call requires a linked scalar C register ABI | 64 | V |
| assembly: opcode=WRMSR; exception recovery required at offset 0: type/data 8, fixup section .text offset 2 | 60 | P |
| assembly: locked opcode=AND8mi; atomic memory update requires typed storage or instruction-result binding | 46 | U |
| assembly: opcode=STI; effect instruction requires its lowering: STI | 36 | P |
| codegen: unimplemented opcode (explicit total) | 0 | U |

Dependency not compiled (source-graph diagnosis, overlapping compiled original roots): **10,984**. It is not a measured verifier verdict. Leading named blockers:

- `_copy_from_user`: 10750 blocked (not compiled, P).

- `copy_from_kernel_nofault`: 10725 blocked (not compiled, V).

- `__ebpfos_bound_apic_call_read`: 10723 blocked (unavailable body or binding, SC).

- `__ebpfos_bound_apic_call_write`: 10722 blocked (unavailable body or binding, SC).

- `__mod_zone_page_state`: 10719 blocked (not compiled, U).
