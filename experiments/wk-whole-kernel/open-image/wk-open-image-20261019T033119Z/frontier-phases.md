**20,032 completed;10,740 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 5,542 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 2,158 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 1,038 | U |
| compile | codegen: unsupported argument ABI | 195 | V |
| compile | types: checked NULL use: undefined pointer requires a defined source operand | 141 | V |
| compile | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 54 | SC |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 1,074 | V |
| compiled load | ownership: # must be referenced or trusted | 911 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 440 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 335 | V |
| compiled load | btf_prototype: Caller passes invalid args into func## ('<symbol>') | 270 | V |
| compiled load | other: pointer store: destination is not writable | 249 | V |

Raw:`results/wk-open-image-20261019T033119Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
