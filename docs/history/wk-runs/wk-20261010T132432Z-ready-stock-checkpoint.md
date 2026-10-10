# Stock checkpoint over all currently ready objects

Raw: `results/wk-20261010T132432Z/ready-stock-checkpoint/`, within the active whole-image batch. The adjacent [CSV](wk-20261010T132432Z-ready-stock-checkpoint.csv) retains every selected original/auxiliary verdict and closure, all normalized cause ranks and overlapping blocker counts, every selected admission/closure change, cache counts and clocks. Compressed `control.py.gz`, `selection.json.gz`, `result.json.gz`, `load-rows.jsonl.gz`, `per-function.jsonl.gz`, `subprogram-verdicts.jsonl.gz`, `verdict-cache-inputs.json.gz`, `audit.py.gz`, `audit.json.gz`, `extract.py.gz` and consoles retain the calculation and complete loaded-object keys. `kvm/cached.tar.gz` retains reused raw triplets; `kvm/0.tar.gz` and `0.serial.gz` retain fresh stock output. Parent `identity.json.gz` records the frozen compiler and canonical LLVM 18.1.3 IR/BTF/stock guest.

The fixed directory snapshot contains **9,757 originals and eight auxiliaries**, all independently compiled and ready to load. The other **11,208 originals are outside the compared cohort**: 7,033 lack compiled bodies, and 4,175 compiled originals lack prepared independent objects at selection. Unprepared entries are not compared as new measured failures. Every graph/dependency calculation uses all **21,309 original/auxiliary compiler outcomes**. Real compiled callees retain global definitions, with existing compiler-kept static helpers checked in caller context; unavailable dependencies keep their real unresolved imports and receive no placeholder bodies. No parent row is modified, no compiler/extractor/preparer is called, and no canonical IR/BTF/image is copied.

Selected originals: **9,757 compiled / 2,337 own-body admitted / 2,203 closure-complete**. Auxiliaries: eight compiled / six admitted / six closed. Across all 9,765 selected objects, 2,343 own bodies admit, 719 reject and 6,703 remain unchecked. Compared with the same original names in completed `110731`, admissions gain **34 and lose zero**, closures gain **33 and lose zero**. The CSV lists every change. These include the earlier integer-result/changed-leaf checkpoints and `bpf_image_ksym_init`; they are not additional gains to sum with those reports. `inode_set_ctime_deleg` admits while its real callee rejects a loop, so it remains outside complete closure. Nine original bodies outside the independent-object selection receive named global successes inside measured callees' bundles; their proofs remain in the full compressed table, without enlarging the compared cohort.

Cause-only ranks over non-admitted selected functions begin as follows; idioms do not partition them. Inline assembly and unimplemented opcode are zero here because this selection contains compiled load objects; their complete-image compiler failures remain visible in [WK STATUS](../../../experiments/wk-whole-kernel/STATUS.md) and the [complete compiler checkpoint](wk-20261010T132432Z-compiler-checkpoint.md).

| Normalized cause | Selected functions |
|---|---:|
| dependency not compiled | 6345 |
| jump complexity limit | 144 |
| infinite loop | 134 |
| nullable-pointer access | 117 |
| verifier stopped at memory store without diagnostic | 99 |
| dependency binding unresolved | 87 |
| scalar memory access | 83 |
| unbounded map-pointer arithmetic | 69 |
| unknown-size BTF prototype | 49 |
| processed-instruction limit | 45 |
| inline assembly | 0 |
| unimplemented opcode | 0 |

All **3,772 uncompiled-callee and 370 unavailable-body/binding ranks** are in the CSV and raw result, with overlapping caller sets. The leading uncompiled blockers are `sized_strscpy` **5,883**, `copy_from_kernel_nofault` **5,878**, `_prb_read_valid` **5,875**, and `__mod_zone_page_state` **5,874**. The unavailable APIC-read binding `__ebpfos_bound_apic_call_read` blocks **5,877** selected callers. Compiled-but-unresolved bindings rank separately: `rcu_sr_normal_gp_cleanup_work` eleven, `ftrace_stub` nine and `__bpf_prog_ret1` six. Missing dependencies supply no caller rejection.

The ordinary exact-object cache reuses **9,670 verdicts**, including 188 records labeled verifier-log capacity, and performs **95 fresh loads** in one stock KVM guest with four vCPUs, 4 GiB and unchanged configuration/limits. Selection/readback takes **50.662136s**, stock-key lookup/archive/loading/attribution **80.709177s**, and the complete checkpoint control **162.755055s**, including its report preparation before independent audit/publication. This is a partial ready-object clock, not a typical-rule or whole-image incremental time. The last completed whole-image single-plugin clock remains 35.10 minutes; the queued replacement measurement has not run.

The independent successful audit takes **94.368777s**, reads **29,295 archive members / 9,765 complete triplets**, reproduces all named outcomes and closure/dependency ranks, and matches every complete ELF/verdict key and actual cached raw payload. It checks actual global root definitions and **4,754 real source-body occurrences** in closed loaded groups against the complete compilation inventory. No compiler/KVM call is added. Whole-load success occurs for 2,208 objects; named own-body admissions are separate. Eleven admitted own-body checks survive capacity-limited whole-load records; unchanged budget/log labels remain explicit.

The first audit failed with `tarfile.ReadError: unexpected end of data` when Python's `r|gz` stream reader reached the concatenated gzip cached archive. `audit-first.py.gz` and `audit-first-console.log.gz` retain this diagnostic, not a successful audit time. The corrected audit opens `gzip.GzipFile` and passes its decoded stream to tar mode `r|`, which reads every member above without changing archive bytes, cache keys, verdicts or the ordinary production reader. A separate host-only three-member readback (`reader-check.py.gz`, JSON/console and CSV) reproduces the failed `r|gz` read in **114.741284s**; ordinary `r:gz` and `gzip.GzipFile+r|` recover the same first triplet's names, sizes and bytes/hashes in **0.007372s / 0.000936s**. These diagnostic clocks are not full-audit speedups. [Reader lesson](../../lessons/cached-log-recompression.md).

Entries are loaded, never executed; no source differential, eBPF boot or BusyBox execution is claimed. Multiple compiler artifacts changed, preventing isolated-rule attribution. The complete canonical batch continues preparing the remaining objects, then reuses only exact-key stock evidence; its whole-image delta and single-plugin timing remain pending. U's corrected typed-store landing and stock/L1 pair remain pending. Borrowed load links/private files are removed only after this analysis and CSV are pushed; compressed raw observations remain.
