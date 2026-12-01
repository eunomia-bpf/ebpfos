# Prepared prior-loss roots: selected L1 KVM feedback

Raw: `results/wk-early-losses-20261011T0630/`; [CSV extract](wk-early-losses-20261011T0630.csv). Parent batch: `results/wk-20261011T052645Z/`; previous audited verdicts: `results/wk-20261011T020934Z/`. The selection contains **all 140 complete prepared objects available at selection time among the 414 recorded earlier admission losses**. Their actual whole ELF objects are borrowed from the in-flight parent, with its frozen loader/result codec, exact field-authority table, image/BTF and original-name mapping. No original IR reader, compiler or preparation call is repeated, and parent rows stay untouched. Real compiled callees remain as the parent's global subprograms; no placeholder is introduced.

This selected cohort has **140 compiled / 136 own-body admitted**. **136 formerly stopped at internal-map ownership and now have named-body success**. Four roots still have named pointer-access rejections: `is_x86_event`, `intel_pmu_is_acr_group`, `fpu__exception_code` (`untrusted_ptr_or_null_`) and `nvl_latency_data` (`mem_or_null`). Their raw load returns and per-subprogram attribution remain separate. Because the descriptor guest and multiple compiler artifacts changed, these are observed recoveries without isolated rule attribution.

The selected fixed-point lower bound is **113** closed roots: every recorded member is admitted by this cohort's named global checks and open dependencies block closure. Unselected, unchecked bodies remain unknown. This is a bound for the selected source graph, **not a new whole-image closure count**. The previous full headline remains 15,578 / 2,545 / 2,398 until the complete parent finishes its named-verdict audit.

All **140 loads are fresh KVM** (zero verdict reuse), in two sequential ordinary batches with four vCPUs and 4,096 MiB each. Stock load/transport/cache work takes **62.175242s**; the broader selected control takes **74.629810s** before final serialization/audit/publication. Neither is a full incremental-rerun clock. These exact whole-object verdicts populate the ordinary shared experiment cache, so the eventual parent verification can reuse them with identical image/BTF/loader/protocol keys. Source entries are never executed. The actual L1 image is `02f0344391264e5dd7de3d15a8ed600074cfe9f6887c734bbeaa8481accb4e89`, BTF `e2bce75af19bc3c3f5614db6e28880e7da0c72183748aef5f455a2a3537abea3`; its configuration and limits match the published image readback.

Independent readback reparses all **140 complete raw triplets**, all **221 named subprogram records**, full parent object bytes, exact verdict keys and field/protocol bytes, ten own-body/load fields and the partial closure fixed point. Everything matches, in **6.616068s**, with zero additional compiler/KVM calls. `audit.json.gz`, `audit.py.gz`, compressed sources/console, complete per-function/named tables and ordinary KVM serial/archive records preserve the calculation. Original-name joining excludes auxiliary aliases from the selected denominator.

Normalized rejection causes rank by cause alone:

| Normalized cause | Selected functions | Owner |
|---|---:|---|
| pointer_provenance: # invalid mem access '<symbol>' | 3 | V |
| pointer_provenance: # invalid mem access 'mem_or_null' | 1 | V |
| inline assembly (explicit total) | 0 | P/U |
| codegen: unimplemented opcode | 0 | U |
| dependency not compiled | 0 | callees |

This prepared cohort has no uncompiled source callee/binding blockers, so its blocking-callee ranking is empty. Twenty-three admitted roots remain outside the partial closed lower bound because not all source members have a named admission in this selection.

No new full-image compiler/readiness gate or verifier limit is introduced. Selected evidence does not measure the remaining loss cohort or other admissions. The sole whole-image controller continues load preparation and the newer committed descriptor image is prepared for its next audited boundary. Only derived load-object symlinks and the private loader/codec scratch are retired after this analysis and CSV are pushed; parent objects, shared cache and compressed raw remain.

After publication `5fa68d6e9` reached `origin/main`, retirement removed 140 derived load-object symlinks and the two private loader/codec files (5650696 bytes). All 140 selected parent objects remain, as do the shared verdict receipts, compressed per-function/named tables, KVM raw records and control/audit recipes. `retirement.json.gz` and its recipe retain the readback. No parent object/unit, canonical input or other workstream’s output was deleted.
