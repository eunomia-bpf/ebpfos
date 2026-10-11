# Complete compiler first-failure movements

Raw: `results/wk-20261011T052645Z/compiler-migrations/`; [CSV extract](wk-20261011T052645Z-compiler-migrations.csv). The compressed result/control read complete independent compiler tables in `results/wk-20261011T020934Z/compiler-checkpoint/` and `results/wk-20261011T052645Z/compiler-checkpoint/`, joined by the authoritative 20,965 original source names. Auxiliaries are excluded from this comparison. The [complete compilation checkpoint](wk-20261011T052645Z-compiler-checkpoint.md) retains all terminal raw-exit/diagnostic and dependency-rank checks. This observer performs zero compiler or KVM calls and modifies no parent compiler/load records.

Originals partition into 15578 still compiled, **451 newly compiled / 0 lost**, 4528 still failed with the same first normalized cause, and **408 still failed with a changed first normalized cause**. The CSV retains every changed original and the full normalized-cause partition (cause alone, never crossed with idioms). A changed cause can reflect a changed instruction, stage or diagnostic wording; it is not independently an admission or proof that one rule fixed a barrier.

Of the 451 compilation gains, **442** formerly stopped at typed CPU/context storage bindings, **6** at unsupported argument ABI, **2** at missing WBINVD descriptors, and **1** at a missing WBNOINVD descriptor. Only **4** newly compiled originals retain an identical extracted input-unit hash; canonical source IR remains unchanged, while descriptor image/BTF and several compiler artifacts changed. These are observed whole-snapshot movements without single-rule attribution.

The former **2,198** typed CPU/context first failures partition completely: **1,625** retain that first cause, **442** compile, and **131** still fail with another first cause. Thus the **573-function reduction** in this cluster is larger than its **442 compilation gains**. The leading newly exposed first causes appear below; all names/causes remain in compressed raw and the CSV.

| Subsequent first cause in the former CPU/context cohort | Originals |
|---|---:|
| assembly: opcode=WRMSR; exception recovery required at offset 0: type/data 8, fixup section .text offset 2 | 27 |
| assembly: opcode=TRAP; typed invalid-opcode exception context and compiled Linux handler required | 23 |
| assembly: opcode=RDMSR; exception recovery required at offset 0: type/data 9, fixup section .text offset 2 | 19 |
| assembly: opcode=POP64r; memory instruction requires its lowering: POP64r | 14 |
| assembly: opcode=CLI; effect instruction requires its lowering: CLI | 12 |
| assembly: opcode=STI; effect instruction requires its lowering: STI | 7 |
| assembly: opcode=MOV64cr; effect instruction requires its lowering: MOV64cr | 4 |
| assembly: opcode=MOV64dr; effect instruction requires its lowering: MOV64dr | 4 |

Regression compilation readback: `bad_inode_rename2` changes from uncompiled to compiled; `bpf_prog_load_check_attach`, `bpf_dynptr_from_skb_rdonly`, `rdinit_setup`, `init_setup` and `rootwait_setup` remain compiled. These are compiler observations only: the named own-body recoveries and complete closures await this batch's actual KVM verdicts. The new guest keeps configuration/limits unchanged; source entries have not executed. No selected control is added to full-image admission totals.

The committed STATUS keeps the previous audited verifier headline and its cause-ranked verifier partition until this full batch completes. The blocker ranking in the compilation checkpoint is source-graph reach, not measured admission gain. Raw compressed tables/controls are retained; no canonical IR/BTF/image or active object/unit is copied or deleted.
