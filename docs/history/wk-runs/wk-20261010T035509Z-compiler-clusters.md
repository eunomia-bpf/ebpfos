# Active whole-image compiler causes and dependency impact

Raw: `results/wk-20261010T035509Z/compiler-clusters/`. [CSV extract](wk-20261010T035509Z-compiler-clusters.csv). Executed `analyze.py.gz`, independent `audit.py.gz` and `obligation-audit.py.gz`, their compressed JSON outputs and per-function/root tables retain this host analysis. Source compiler logs remain in `results/wk-20261010T035509Z/compile.zip`; the comparison is the completed `results/wk-20261010T001808Z/` snapshot. Both have the same canonical IR/BTF/image. Canonical assets were referenced without copying them. No compiler or KVM invocation occurred and no new admission, entry execution or closure-complete result is claimed.

Compilation completed for 13,875/20,965 originals and 226/357 auxiliaries, total 14,101 emitted bodies. Originals gained 25 and lost one (+24), so original failures fell **7,114 → 7,090**. Actual saved terminal compiler logs were reparsed, and failures ranked by normalized cause alone. Idiom sets do not split these cause counts. The CSV retains all 84 current/previous cause rows, including vanished causes, plus all 4,492 current source-graph blocking callees, rather than only the displayed leaders. This is a compilation-only update; the completed stock cluster table remains in WK STATUS until the full run is audited.

| Normalized compiler cause | Previous | Current | Delta | Owner |
|---|---:|---:|---:|---|
| assembly: typed CPU/context storage binding required | 3711 | 3711 | +0 | U |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | 2168 | +0 | SC |
| assembly: opcode=TRAP; instruction or operand lowering required | 252 | 252 | +0 | P |
| codegen: unimplemented opcode | 106 | 106 | +0 | U |
| codegen: unsupported argument ABI | 90 | 90 | +0 | V |
| assembly: opcode=STAC; instruction or operand lowering required | 89 | 89 | +0 | P |
| assembly: Linux exception recovery (RDMSR, type 9) | 68 | 68 | +0 | P |
| assembly: opcode=OR8mi; instruction or operand lowering required | 82 | 61 | -21 | P |
| assembly: opcode=CLI; instruction or operand lowering required | 60 | 60 | +0 | P |
| assembly: opcode=CALL64pcrel32; instruction or operand lowering required | 50 | 50 | +0 | P |
| codegen: aggregate returns are not supported | 37 | 37 | +0 | V |
| assembly: Linux exception recovery (WRMSR, type 8) | 31 | 31 | +0 | P |
| assembly: opcode=AND8mi; instruction or operand lowering required | 29 | 29 | +0 | P |
| codegen: only small returns supported | 29 | 28 | -1 | V |
| assembly: opcode=OUT8rr; instruction or operand lowering required | 23 | 23 | +0 | P |

The largest CPU/context storage and indirect-target causes remain unchanged. OR8mi residuals fell **82 → 61**. The improved RMW diagnostics identify **23 pointer-exchange proof obligations and 22 missing KOperation bindings**. An independent per-function join confirms all 45 originals were uncompiled in both snapshots; these are clarified remaining obligations, not newly emitted or admitted bodies. The first obligation-audit fixture accidentally counted two auxiliaries, yielding 47; its script/error are retained, and the corrected original-name filter reproduces 45. This observed scope trap is recorded in the per-function lesson in the same publication.

There are **9,119 compiled original roots with missing source dependencies**, versus 9,098 (+21), and 8,902 with external/indirect open edges versus 8,881. The graph ranks count each compiled original caller once per missing callee; sets overlap. The source graph alone excludes additional ELF/storage externs discovered later by libbpf, and includes compiled roots regardless of whether a previous stock check admitted them. Consequently these counts cannot replace or be directly compared with the completed stock failure/dependency table. Removing one blocker does not establish that all other bodies, bindings and own-body checks pass.

| Missing callee | Current compiled roots blocked | Delta | State | Owner |
|---|---:|---:|---|---|
| `sized_strscpy` | 8773 | +21 | not compiled | P |
| `__ebpfos_bound_apic_call_read` | 8758 | +21 | unavailable body or binding | SC |
| `copy_from_kernel_nofault` | 8758 | +21 | not compiled | U |
| `_prb_read_valid` | 8755 | +21 | not compiled | U |
| `__mod_zone_page_state` | 8754 | +21 | not compiled | U |
| `ktime_get_with_offset` | 8753 | +21 | not compiled | SC |
| `mod_node_page_state` | 8751 | +21 | not compiled | U |
| `strncpy_from_user` | 8749 | +21 | not compiled | P |
| `cpu_util` | 8748 | +21 | not compiled | U |
| `ktime_get` | 8748 | +21 | not compiled | SC |

Independent reverse reachability matched the top 25 callee counts in each snapshot (**50 checks**) and all **21,322** current compilation flags/stages/input hashes matched their frozen checkpoint. It also checked the 7,090-original failure total. The two-snapshot normalization/reachability analysis took **302.572475 seconds**, with the separate reverse/table audit taking **2.614154 seconds**. These clocks measure host reporting only, not a compiler rerun or incremental end-to-end latency. No changed-plugin variant was prewarmed. The sole full KVM batch and queued single-plugin replay continue; complete admission/closure deltas and single-rule timing remain pending.
