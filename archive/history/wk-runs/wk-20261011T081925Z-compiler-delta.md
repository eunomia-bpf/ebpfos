# Complete compiler delta on the refreshed L1 descriptor

Raw: `results/wk-20261011T081925Z/compiler-delta/`; parent compiler records: `results/wk-20261011T081925Z/compile.zip`. [CSV extract](wk-20261011T081925Z-compiler-delta.csv). This saved-output readback makes **zero compiler/KVM calls** and changes no compiler/load rows. `control.py.gz`, `result.json.gz` and the compressed extract retain the full calculation, source-name join, cause partition and independent blocker checks. The parent [automatic checkpoint/CSV](wk-20261011T081925Z.md) was already pushed before this additional audit.

All **21,396** prepared units have terminal independent compiler rows: **17,217/20,965 originals** and **353/431 auxiliaries** emitted. Versus the completed `052645Z` compiler table: **+1,188 gained, zero lost**. The original partition is 16,029 still compiled, 1,188 gained, 3,657 still failed with the same normalized first cause, and 91 still failed with a changed first cause. The CSV includes every changed original. Admission and closure remain pending this batch's actual named-subprogram KVM audit; no source entry executes.

Of the gains, 1,065 formerly failed at typed CPU/context bindings, 67 at locked OR8, 41 at locked AND8, 14 at argument ABI, and one at a missing MOV32rs descriptor. The typed-binding first-cause cluster shrinks 1,625→497 (1,128), larger than its 1,065 compilation gains. A changed first cause does not establish admission or independently price an idiom. Cause keys are ranked alone; idiom sets never split the ranking.

Canonical IR, source BTF, source table and linker map are unchanged. Guest image SHA256 changes `02f034439126`→`29ff660fa443`, with fresh matching descriptor BTF and zero configuration delta. Seven compiler artifacts differ: assembly, bindings, driver, field-tool, kop-bindings, subprograms and units. This is an explicit cross-descriptor/compiler comparison, **not isolated rule credit**. The automatic checkpoint correctly has no matching-image baseline/delta. The unchanged verifier limits and the previously approved [stock/L1 paired result](wk-l1-delta-20261011T003008Z.md) remain separate.

All **3,826** failed terminal logs (originals and auxiliaries) have a nonzero raw exit and a normalized cause matching the compressed compilation table. All 25 leading blocker counts match independent reverse-edge searches. The dependency row below counts compiled original roots reaching an uncompiled source callee; unavailable bodies/bindings also appear in the overlapping named ranking. These source obligations are **not verifier verdicts** and cannot be summed or translated into predicted admissions.

| Normalized compiler cause / separate source obligation | Originals | Owner |
|---|---:|---|
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2186 | SC |
| inline assembly: typed CPU/context storage binding required | 497 | U |
| inline assembly: opcode=TRAP; typed invalid-opcode exception context and compiled Linux handler required | 306 | P |
| inline assembly: opcode=STAC; effect instruction requires its lowering: STAC | 149 | P |
| inline assembly: opcode=RDMSR; exception recovery required at offset 0: type/data 9, fixup section .text offset 2 | 97 | P |
| inline assembly: opcode=CLI; effect instruction requires its lowering: CLI | 86 | P |
| inline assembly: opcode=CALL64pcrel32; call requires a linked scalar C register ABI | 69 | V |
| inline assembly: opcode=WRMSR; exception recovery required at offset 0: type/data 8, fixup section .text offset 2 | 61 | P |
| codegen: unsupported argument ABI | 59 | V |
| inline assembly: opcode=STI; effect instruction requires its lowering: STI | 43 | P |
| codegen: BPF stack limit exceeded | 28 | U |
| inline assembly: opcode=POP64r; memory instruction requires its lowering: POP64r | 22 | P |
| codegen: unimplemented opcode (explicit total) | 0 | U |
| dependency not compiled (overlapping source roots; no verdict) | 12111 | P/U/V/SC |

Leading missing callees/bindings by compiled originals blocked (overlapping): `_copy_from_user` 11887 (not compiled); `copy_from_kernel_nofault` 11862 (not compiled); `__ebpfos_bound_apic_call_read` 11860 (unavailable body or binding); `__ebpfos_bound_apic_call_write` 11859 (unavailable body or binding); `__mod_zone_page_state` 11856 (not compiled). Full ranked causes and top 25 independently checked blockers are in the CSV.

The saved setup/compile cache clock is **2068.227487s / 34.47min**; all 21,396 function results execute under the changed descriptor context. It excludes preparation, KVM and final reporting/publication, so it is neither warm single-rule latency nor a completed incremental rerun. Observer computation before serialization/publication takes 18.635573s. The frozen single-plugin replay remains queued after the full baseline audit; latest completed replay is 34.37min and the minutes target is unmet.

A preliminary host identity read queried absent `inputs`; the producer uses `input`. The retained `identity-field-error.log.gz` and `identity-schema-readback.json.gz` preserve this recurrence and actual keys; the corrected comparison uses the producer schema. No failed read was published as a compiler delta. Raw remains compressed, with active load objects/units retained until the completed per-function table and its analysis/CSV are pushed. No canonical IR/BTF/image is copied.
