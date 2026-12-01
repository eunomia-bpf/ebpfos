# Newly prepared prior-loss roots: selected L1 KVM feedback

Raw: `results/wk-early-losses-20261011T0634/`; [CSV extract](wk-early-losses-20261011T0634.csv). Parent: `results/wk-20261011T052645Z/`; prior audited verdicts: `results/wk-20261011T020934Z/`. The selection includes every complete prepared object available at selection time among the 414 prior admission losses, **excluding the [previous 140-root cohort](wk-early-losses-20261011T0630.md)**. All **74 newly available original roots** are selected by their saved original names, with no outcome-based selection. Their whole BPF ELFs, frozen loader/result codec, exact field-authority table and original/debug-name mapping are borrowed from the parent. No IR reader, compiler or preparation is repeated. Real compiled callees remain global subprograms; no placeholders are introduced. Parent rows are untouched.

This bounded cohort reports **74 compiled / 71 own-body admitted / 65 selected closure-complete lower bound**. All 71 recovered bodies previously stopped at internal-map ownership. `dma_vmap_noncontiguous` still rejects `R1 invalid mem access 'untrusted_ptr_or_null_'`; `ftrace_ops_test` rejects the same access through R3 (owner V). `set_sched_topology` remains **not checked**, with libbpf reporting kernel BTF missing at `/sys/kernel/btf/vmlinux` followed by `Error loading vmlinux BTF: -ESRCH`; its raw verifier log is empty. This repeats its earlier metadata stop, not a new measured body rejection. No cause for the missing guest BTF is established by these logs.

Across the two disjoint selected cohorts, **207 of 214 previously lost bodies now have named admission**, six still have named pointer rejections and one remains unchecked. The other 200 recorded losses and all other original functions are outside this checkpoint. The guest image and multiple compiler artifacts changed, preventing isolated rule attribution. The full production headline remains 15,578 compiled / 2,545 admitted / 2,398 closed until the parent completes its whole-image audit.

Closure is the greatest fixed point over the complete parent source graph, including auxiliaries, conjoining named own-body admissions and excluding open edges. Unselected unchecked bodies remain unknown. The **65** bound applies only to roots in this cohort; six admitted roots lack complete named member coverage here. No selected source closure has an uncompiled callee or unavailable binding, so the selected blocking-callee ranking is empty. The whole-image blocker ranking remains in STATUS and the compiler checkpoint.

All **74 loads are fresh KVM**, zero verdict reuse, in one ordinary batch with four vCPUs and 4,096 MiB. Load/transport/cache work takes **16.441030s**; the broader selected control takes **28.767511s** before serialization/audit/publication. These are bounded feedback clocks, **not a full incremental rerun time**. Exact whole-object verdicts populate the shared experiment cache for the parent to reuse with identical image/BTF/loader/protocol keys. Entries are never executed. The actual L1 image is `02f0344391264e5dd7de3d15a8ed600074cfe9f6887c734bbeaa8481accb4e89`, BTF `e2bce75af19bc3c3f5614db6e28880e7da0c72183748aef5f455a2a3537abea3`; configuration and limits match its published readback.

Independent readback reparses all **74 complete raw triplets**, **95 named subprogram records**, parent object bytes and full verdict/protocol keys, ten separate load/own-body fields and the partial closure fixed point. All match in **4.586895s**, with zero additional compiler or KVM calls. Compressed per-function and named-subprogram tables, actual KVM serial/archive records, control/audit recipes and console logs remain in the cited raw directory.

Normalized causes rank independently of idiom sets; complete idiom breakdowns remain in `result.json.gz`:

| Normalized cause | Selected functions | Owner |
|---|---:|---|
| pointer_provenance: # invalid mem access '<symbol>' | 2 | V |
| btf_metadata: libbpf: Error loading vmlinux BTF: -ESRCH | 1 | V |
| inline assembly (explicit total) | 0 | P/U |
| codegen: unimplemented opcode | 0 | U |
| dependency not compiled | 0 | callees |

The sole whole-image controller continues preparation. The 34-operation e87ba7d05 image is built/read back and queued for its audited boundary, with fresh matching descriptor/BTF compilation. The post-optimization single-plugin timing replay remains scheduled after that descriptor baseline. No verifier budget or admission check changes. After publication, this selected run's derived object symlinks and private loader/codec scratch are retired; parent objects, shared receipts and compressed evidence remain.

After analysis and CSV publication `ef7f173ff` reached `origin/main`, retirement removed 74 derived load-object symlinks and two private loader/codec files (5650696 bytes). All 74 parent objects, exact verdict cache receipts, compressed per-function/named tables and raw KVM records remain. `retirement.json.gz` and its recipe retain the readback. No parent unit/object, canonical input or other workstream’s output was removed.
