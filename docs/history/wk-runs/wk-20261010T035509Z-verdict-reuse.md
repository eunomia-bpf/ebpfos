# Unchanged stock-verdict reuse at whole-image scale

Raw: `results/wk-20261010T035509Z/verdict-reuse/`. [CSV extract](wk-20261010T035509Z-verdict-reuse.csv), **712,511 bytes**, includes all 10,849 selected roots' own-body verdicts, load return codes and dependency status, all 57 normalized causes, the ten leading blockers and timing/count data. Compressed control, audit and clustering scripts, their consoles, implementation snapshots, selection, per-function table, cache inputs and `kvm/cached.tar.gz` retain the measured diagnostic and actual reused stock triplets.

Selection found **13,592 complete prepared objects** in active `035509`: **10,849** had exact stock-verdict cache records, **2,743** did not and were excluded. No partial gzip was encountered. Later preparations were outside the selection. The control borrowed the existing load-object directory by symlink and read the frozen loader and image/BTF identities; canonical inputs and load objects were never copied. Each key hashes the complete loaded ELF, including its real callee bodies and BTF prototypes, plus the image, BTF, loader and load protocol. Source dependencies remain explicit; no body is invented to close an edge.

The ordinary `verify_all` path reused all **10,849 verdicts in 23.890918 seconds**. A callback made any guest launch fail, and the operation counter contains only `stock_load_reused=10849`: **zero new KVM or compiler calls**. Selection and key capture took **95.473515 seconds** separately. A post-timing audit matched every object's hash, complete key, original record origin and all three cached payload hashes in the published archive, taking **12.869319 seconds**. A further **46.271139-second** attribution check reparsed the archive using the recorded source-name map, matched every selected admission to a named global success in the actual stock logs and checked load return codes. Selection, both audits, table rewriting, analysis, push and cleanup are outside the reuse timer. This measures a selected unchanged verdict phase, not a full rerun or changed-rule total.

Reused results: **2,517 own-body admitted**, **749 own-body rejected**, **7,583 not checked**; **2,458 successful loads**. Sixty roots have named admission despite their load failing later; one load succeeded without a named root admission. There are **7,340 dependency-not-compiled stops** and **110 unresolved compiled-dependency bindings**. These are historical stock results for matching objects, not new admission gains, execution of the entries or a completed closure count. This selection contains already compiled originals and auxiliaries; compiler-failure clusters remain in the full-image STATUS rather than this table.

| Normalized cause | Selected functions |
|---|---:|
| dependency not compiled | 7340 |
| loop_bound: infinite loop detected at insn # | 152 |
| pointer_provenance: # invalid mem access 'mem_or_null' | 124 |
| dependency binding unresolved | 110 |
| verifier stopped at memory store without diagnostic | 109 |
| btf_prototype: arg## reference type size cannot be determined | 91 |
| pointer_provenance: # invalid mem access 'scalar' | 79 |
| return_abi: non-scalar map_value at subprogram exit | 55 |
| pointer_provenance: pointer arithmetic on mem_or_null prohibited | 54 |
| verifier_limit: sequence of jumps too complex | 33 |

Missing-callee ranks overlap: `sized_strscpy` blocks **6,845** selected functions (P); unavailable `__ebpfos_bound_apic_call_read` **6,838** (SC); `copy_from_kernel_nofault` **6,837** (U); `_prb_read_valid` **6,835** (U); `__mod_zone_page_state` **6,833** (U). The CSV retains the ten leading ranks; `clusters.json.gz` retains all **4,493** missing/unavailable dependency ranks. Counts select these roots while classifying callees against the complete current compilation inventory.

The first diagnostic accounting mislabeled the own-body `admitted` flag as whole-load success and used underscores instead of the stored spaced dependency label. Corrected accounting uses actual `rc` and the normal reporting parser, without recompiling or launching a guest. `result-first-accounting.json.gz`, the first table, executed script and console remain alongside the corrected result, table and audit. The full baseline and queued single-plugin replay continue; completed whole-image totals remain unchanged until their audit finishes. This control produced no new load objects or intermediate units; its borrowed symlinks are removed only after analysis/CSV publication.

After analysis and CSV publication `99d46c393` reached `origin/main`, the two borrowed symlinks were removed. This removed zero payload bytes and left the active batch’s objects and source-name table untouched. Compressed triplets, both accounting tables, audits and `cleanup.json.gz` remain.

The published CSV audit matches every count/timing metric to the corrected result, checks all 10,849 unique roots and normalized-cause totals, and independently confirms the 60 failing loads with named admission and one successful load without it (`csv-audit.json.gz`).
