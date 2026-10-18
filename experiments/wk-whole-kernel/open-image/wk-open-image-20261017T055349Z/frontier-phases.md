**20,736 completed;10,964 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 5,335 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 2,291 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 1,766 | U |
| compile | codegen: unsupported argument ABI | 199 | V |
| compile | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 54 | SC |
| compile | codegen: BPF stack limit exceeded | 33 | U |
| compiled load | ownership: # must be referenced or trusted | 936 | U |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 920 | V |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 887 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 460 | V |
| compiled load | btf_prototype: Caller passes invalid args into func## ('<symbol>') | 361 | V |
| compiled load | other: pointer store: destination is not writable | 234 | V |

Raw:`results/wk-open-image-20261017T055349Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.

Snapshot: published batches through0323;24 host reporting controls pass. The initial repository-relative `--raw` invocation failed at report path formatting; `render` now normalizes it once. Compressed diagnostic logs: `results/wk-open-image-20261017T055349Z/frontier-{phase-controls,cause-controls,relative-path-refusal}.log.gz`. No verdict or compilation count was changed by these controls.
