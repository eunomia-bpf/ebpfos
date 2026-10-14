# Open-boundary BusyBox root compilation checkpoint

**757/1,012 roots compile; 255 do not.** Support compilation, load preparation and caller KVM admission remain pending. Even if every compiled root admitted with its closure, this frozen compiler's ceiling is 53 below the 810-function target. No own-body or closure gain is claimed.

[Counts](wk-busybox-open-scoped-20261014-compilation.csv), [all root compilation verdicts/named diagnostics](wk-busybox-open-scoped-20261014-compilation-functions.csv) and [cause-first groups/owners](wk-busybox-open-scoped-20261014-compilation-causes.csv) extract the completed original-root group from `results/wk-busybox-open-scope-20261014/root-compilation-checkpoint.json.gz`. The underlying compressed compiler exits remain in that run's `compile/`. Missing compilation by owner: SC 127; V 109; P 15; U 4. These are first compiler stops; later barriers may remain masked.

| Normalized cause | Roots | Owner |
|---|---:|---|
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 117 | SC |
| native-boundary: source ABI differs from matching-image FUNC_PROTO | 105 | V |
| types: unmaterialized native function address | 10 | SC |
| codegen: only small returns supported | 4 | V |
| assembly: opcode=CALL64pcrel32; C call requires side effects and a proved clear direction flag | 4 | P |
| assembly: typed CPU/context storage binding required | 3 | U |
| codegen: unimplemented opcode | 0 | U |
| dependency not compiled (load phase pending) | 0 | P/U/V/SC (callees) |

The native ABI refusal occurs in 105 roots across 55 distinct callee names. The old normalizer embedded each bare callee name in the cause and fragmented this common failure. Reporting now ranks it as one cause while retaining every named diagnostic; the prototype checker and compiler outputs are unchanged. Thirteen cause-reporting controls pass, including the observed three-name grouping, named breakdown and owner V. Raw `native-abi-reporting-controls.json.gz` records their output and the reporting source. This reporting repair changes no verdict, verifier semantic, budget or active compiler input.

The independently measured bodies use lowering/extraction pin `bd50987d7b379309b147975c57983934649b2d8e`, with the separately identified metadata inventory reader from the [reader repair](wk-busybox-open-scoped-20261014-reader.md). P's image remains `2922b6f3174a`, BTF `1e8a7570b1a3` and provided definition `f1d3eeea7e97`; original root bodies are exempted from native marking and real support bodies are discovered after native marking. This is a host compilation checkpoint, distinct from P's registration boot and the pending caller KVM cohort. The active whole-image batch stays unchanged.

[Native ABI callee ranking](wk-busybox-open-scoped-20261014-compilation-native-abi-callees.csv) groups the 105 refused callers by their 55 named interfaces. The largest are `__mutex_unlock_slowpath` 22; `do_getname` 5; `in_group_p` 5; `__tlb_gather_mmu` 4; `current_time` 4. These are import prototype refusals, not uncompiled native bodies or verifier rejections. Every ranked row retains all affected roots; the extract partitions the same 105-root checkpoint without another compile or guest.
