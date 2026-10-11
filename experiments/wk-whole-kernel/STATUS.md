# Whole-image batch

Last completed run: compiled **16029/20,965**; own-body admitted **2948/20,965**; closure-complete **2729/20,965**. All-eBPF boot/BusyBox untested.

[Complete cross-image delta/CSV](../../docs/history/wk-runs/wk-20261011T052645Z-descriptor-delta.md) versus production `020934Z`: compiled **+451**, own-body admitted **+403**, closure-complete **+331**; zero losses in all three. Canonical IR/source BTF unchanged; compiler, loader and descriptor guest changed. No isolated rule credit. First full baseline on this descriptor image.

Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `02f034439126` KVM, limits unchanged. Own-body admission is this verifier’s named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Cold descriptor population: **172.06min** through report/audit/publication and payload retention, before cache pruning; 214 reused stock loads, 14456 new KVM loads. Cached raw logs undergo the same named-body/closure audit. Latest complete frozen single-plugin replay remains **34.37min, minutes target unmet** ([analysis/CSV](../../docs/history/wk-runs/wk-20261011T045218Z.md)); frozen plugin replay is queued after the new descriptor baseline audit. [UART baud control/CSV](../../docs/history/wk-runs/wk-20261011T052645Z-uart-baud.md): no improvement; transport retained.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9859 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2180 | SC |
| inline assembly: typed CPU/context storage binding required | 1625 | U |
| component_link: ptr @llvm.compiler.used | 1309 | SC |
| pointer_provenance: # invalid mem access 'mem_or_null' | 298 | V |
| inline assembly: opcode=TRAP; typed invalid-opcode exception context and compiled Linux handler required | 292 | P |
| verifier_limit: The sequence of # jumps is too complex. | 220 | U |
| loop_bound: infinite loop detected at insn # | 190 | U |
| linked_assembly-requirements: error: unlowered x86 assembly: segmented opcode=MOV64rm; typed CPU/context storage binding | 144 | U |
| inline assembly: opcode=STAC; effect instruction requires its lowering: STAC | 143 | P |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 121 | V |
| pointer_provenance: # invalid mem access 'scalar' | 120 | V |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 94 | V |
| inline assembly: opcode=RDMSR; exception recovery required at offset 0: type/data 9, fixup section .text offset 2 | 89 | P |
| verifier stopped at memory store without diagnostic | 82 | U |
| inline assembly: locked opcode=OR8mi; atomic memory update requires typed storage or instruction-result binding | 79 | U |
| btf_metadata: libbpf: Error loading vmlinux BTF: -ESRCH | 79 | V |
| linked_assembly-requirements: error: unlowered x86 assembly: segmented opcode=MOV32rm; typed CPU/context storage binding | 79 | U |
| codegen: unsupported argument ABI | 77 | V |
| codegen: unimplemented opcode | 0 | U |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `_copy_from_user` 10945 (not compiled, P); `copy_from_kernel_nofault` 10920 (not compiled, V); `__ebpfos_bound_apic_call_read` 10918 (unavailable body or binding, SC); `__ebpfos_bound_apic_call_write` 10917 (unavailable body or binding, SC); `__mod_zone_page_state` 10914 (not compiled, U). Unresolved extern bindings to compiled functions (SC): `strlen` 1.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261011T052645Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

Running: `python3 experiments/wk-whole-kernel/run.py --watch --kernel-build /workspaces/repository/.build/wk-typed-store-a79e8e343/image` (all cores). [Sole controller startup/CSV](../../docs/history/wk-runs/wk-20261011T081925Z-start.md): `081925Z` adopted the verified [a79e8e343 image](../../docs/history/wk-runs/wk-typed-store-image-a79e8e343.md): 46 operations, unchanged configuration/limits; fresh descriptor compilation. This snapshot mounts guest sysfs. [Complete compiler checkpoint/CSV](../../docs/history/wk-runs/wk-20261011T081925Z.md): **17217/20965 originals**, 353/431 auxiliaries; [audited compiler delta/CSV](../../docs/history/wk-runs/wk-20261011T081925Z-compiler-delta.md) **+1188 gained, zero lost** versus `052645Z`; admission/closure pending. [Partial preparation/CSV](../../docs/history/wk-runs/wk-20261011T081925Z-preparation-checkpoint.md): 400 of 1309 previous retained-global stops now have load ELFs; two stop later, 907 pending; no KVM admission claim. [Automatic compiler checkpoints/CSV](../../docs/history/wk-runs/wk-compiler-checkpoint-20261011.md) publish joined compile feedback before loads. [Terminal preparation-failure reuse/CSV](../../docs/history/wk-runs/wk-preparation-failure-cache-20261011.md) is verified for next-phase adoption. [Linked preparation causes/CSV](../../docs/history/wk-runs/wk-linked-preparation-causes-20261011.md): raw enrichment groups the common storage barrier; legacy partitions persist until enriched. The [initial paired stock/L1 result](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md) remains separate. [Migrated descriptor build startup/CSV](../../docs/history/wk-runs/wk-typed-store-image-743b4ca42-start.md): 743b4ca42 is built, read back and queued ([analysis/CSV](../../docs/history/wk-runs/wk-typed-store-image-743b4ca42.md)); same configuration/limits. Refresh follows this baseline and timing replay.
