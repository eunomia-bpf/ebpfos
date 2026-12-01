# Newly prepared prior losses: selected L1 KVM feedback

Raw: `results/wk-early-losses-20261011T0730/`; [CSV extract](wk-early-losses-20261011T0730.csv). Parent: `results/wk-20261011T052645Z/`; prior audited verdicts: `results/wk-20261011T020934Z/`. All newly complete prepared objects available at selection time among 414 prior named admission losses are selected, excluding the previous five disjoint cohorts (313 roots). **37 disjoint originals** are selected before observing outcomes. The earlier readiness census found 28 objects; preparation continued until actual selection captured 37. The complete source-derived BPF ELFs, real compiled global callee bodies, frozen loader/result codec, exact field-authority table and original/debug-name mapping are borrowed from the sole parent. No compiler, IR reader or preparation call repeats, no placeholder is introduced, and parent rows remain untouched.

This bounded cohort reports **37 compiled / 35 own-body admitted / 27 selected closure-complete lower bound**. Recovered prior causes: `{"map_ownership: map is exclusively owned by another BPF program": 35}`. Multiple compiler artifacts, descriptor image and metadata differ from the older full baseline; this supplies regression feedback with no isolated rule attribution or full-image credit. Named failures are:

- `acpi_hw_get_gpe_register_bit`: R1 invalid mem access 'untrusted_ptr_or_null_'; named verdict `rejected`; whole load `verifier_failure`.
- `tty_devnum`: R2 invalid mem access 'untrusted_ptr_or_null_'; named verdict `rejected`; whole load `verifier_failure`.

Per-subprogram attribution and whole-load return codes remain separate. No selected source closure has an uncompiled callee or unavailable binding; the selected blocking-callee ranking is empty. The selected fixed point follows the complete source graph, including auxiliaries and open edges. Admitted roots without complete named source-member coverage remain outside its lower bound. Another **64** of the 414 prior losses remain outside these six disjoint selected cohorts. Differing old/new guest sysfs protocols prevent an aggregate same-protocol whole-image verdict claim. The full headline remains 15,578 compiled / 2,545 admitted / 2,398 closed while the parent continues.

The actual protocol retains `guest_sysfs=mounted before loading`. The first 214-root cohorts and still-running parent use their frozen older unmounted protocol. Exact receipts enter the shared experiment cache with the mounted key and cannot be reused by that parent or another descriptor image. All **37 loads are fresh KVM**, zero verdict reuse, in one ordinary four-vCPU, 4,096-MiB batch. Entries are never executed. Actual L1 image SHA256 `02f0344391264e5dd7de3d15a8ed600074cfe9f6887c734bbeaa8481accb4e89`, BTF `e2bce75af19bc3c3f5614db6e28880e7da0c72183748aef5f455a2a3537abea3`, loader `a0c3a1241da90f396f2a8dcc2fe281286b0823d511422cc6d6a29d46aa191680` are retained; configuration and verifier limits match the [image readback](wk-typed-store-image-9aa2fda47.md).

Load/transport/cache phase takes **19.488064s**; broader selected control **31.861656s**, before serialization/audit/publication. Neither is a full-image incremental rerun clock. Independent readback reparses all **37 complete raw triplets**, **58 named subprogram records**, parent complete-object bytes, exact object/image/BTF/loader/protocol keys, ten own-body/load fields and the partial fixed point. All match in **5.235594s**, with no additional compiler or KVM calls. Compressed per-function/named tables, actual KVM serial/archive output and executed recipes retain the evidence.

Normalized causes rank alone; idiom/diagnostic breakdowns remain in `result.json.gz`:

| Normalized cause | Selected functions |
|---|---:|
| pointer_provenance: # invalid mem access '<symbol>' | 2 |
| inline assembly (explicit total) | 0 |
| codegen: unimplemented opcode | 0 |
| dependency not compiled | 0 |

The sole whole-image controller continues; its verified a79e8e343 descriptor refresh and frozen one-plugin timing replay remain queued at completed audited boundaries. Only this diagnostic's derived load-object symlinks and private loader/codec scratch are retired after analysis and CSV publication. Parent objects, exact cache receipts and compressed evidence remain. No canonical IR, BTF or image is copied.

After analysis and CSV publication `1e63d9a11` reached `origin/main`, retirement removed 37 derived load-object symlinks and two private loader/codec files (5650696 bytes). All 37 parent objects, exact verdict cache receipts, compressed per-function/named tables and raw KVM records remain. `retirement.json.gz` and its recipe retain the readback. No parent unit/object, canonical input or other workstream’s output was removed.
