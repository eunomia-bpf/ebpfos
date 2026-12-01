# Newly prepared memory/BTF regression roots: selected L1 KVM feedback

Raw: `results/wk-early-losses-20261011T0704/`; [CSV extract](wk-early-losses-20261011T0704.csv). Parent: `results/wk-20261011T052645Z/`; prior audited verdicts: `results/wk-20261011T020934Z/`. This selection covers all 21 newly complete prepared objects available at selection time among the 414 prior named admission losses, excluding the disjoint 140-, 74- and 29-root cohorts. Saved original names determine selection before verdicts; two more objects became complete after the initial 19-root census. Whole BPF ELFs, real compiled callees as global subprograms, frozen loader/result codec, exact field authority and original/debug-name mapping are borrowed from the sole parent. No compiler, IR reader or preparation call repeats, no placeholder is introduced, and parent rows remain untouched.

The cohort measures **21 compiled / 18 own-body admitted / 15 selected closure-complete lower bound**. Eighteen previously map-stopped bodies now have named global success. Three admitted roots lack full named source-member coverage in this check; their closure remains unknown. Another 150 prior losses remain outside the four disjoint selected cohorts. Multiple compiler artifacts, descriptor image and load protocol differ from the prior full baseline, so this supplies no isolated rule credit or whole-image count. The full baseline remains 15,578 compiled / 2,545 admitted / 2,398 closed while the parent continues.

`check_css_task_iter_allowlist` retains `R2 invalid mem access 'untrusted_ptr_or_null_'`; `bpf_attach_type_to_tramp` retains the same access through R1. `btf_member_is_reg_int` moves past its prior internal-map stop to a named memory-bounds rejection: `invalid access to memory, mem_size=0 off=0 size=248` (owner V). Removing an earlier load stop does not establish admission of the body behind it. There are no selected uncompiled callees or unavailable bindings; the selected blocking-callee ranking is empty. Whole-load outcomes and named per-subprogram attribution remain separate.

Normalized causes rank alone, with idiom and diagnostic breakdowns in `result.json.gz`:

| Normalized cause | Selected functions | Owner |
|---|---:|---|
| pointer_provenance: # invalid mem access '<symbol>' | 2 | V |
| memory_bounds: invalid access to memory, mem_size=# off=# size=# | 1 | V |
| inline assembly (explicit total) | 0 | P/U |
| codegen: unimplemented opcode | 0 | U |
| dependency not compiled | 0 | callees |

All **21 loads are fresh KVM**, zero verdict reuse, in one ordinary four-vCPU, 4,096-MiB batch. The actual L1 image is `02f0344391264e5dd7de3d15a8ed600074cfe9f6887c734bbeaa8481accb4e89`, BTF `e2bce75af19bc3c3f5614db6e28880e7da0c72183748aef5f455a2a3537abea3`, with unchanged configuration and verifier limits. The repaired mounted-sysfs protocol matches the preceding 29-root control, but differs from the first 214 selected roots and still-running parent's frozen unmounted protocol. These verdict receipts cannot be reused by that parent or another descriptor image. Entries are never executed.

Load/transport/cache phase takes **12.841727s**; broader selected control **25.063749s**, before serialization/audit/publication. Neither is a whole-image incremental rerun clock. Independent readback reparses **21 complete raw triplets**, **37 named subprogram records**, parent whole-object bytes, exact verdict/protocol keys, ten own-body/load fields and the source-graph partial fixed point; all match in **5.005566s**, with no extra compiler or KVM calls. An initial audit invocation preceded `result.json.gz` publication and failed with FileNotFoundError before any audit or tool call; `audit-before-result-failure.log.gz` retains that host orchestration failure. The completed audit follows the actual result publication.

Compressed per-function/named tables, actual KVM serial/archive output, executed control/audit/publication recipes and runner source retain evidence. The sole full-image controller continues; the read-back e87ba7d05 descriptor image remains queued at its audited boundary, followed by the one-plugin timing replay. Only this diagnostic's derived load-object symlinks and private loader/codec scratch are retired after analysis and CSV are pushed. Parent objects, cache receipts and compressed evidence remain; no canonical IR, BTF or image is copied.

After analysis and CSV publication `020266568` reached `origin/main`, retirement removed 21 derived load-object symlinks and two private loader/codec files (5650696 bytes). All 21 parent objects, exact verdict cache receipts, compressed per-function/named tables and raw KVM records remain. `retirement.json.gz` and its recipe retain the readback. No parent unit/object, canonical input or other workstream’s output was removed.
