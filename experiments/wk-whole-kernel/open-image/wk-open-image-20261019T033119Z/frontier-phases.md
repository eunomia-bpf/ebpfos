**18,432 completed;10,012 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 5,065 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 1,802 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 1,023 | U |
| compile | codegen: unsupported argument ABI | 181 | V |
| compile | types: checked NULL use: undefined pointer requires a defined source operand | 134 | V |
| compile | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 51 | SC |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 1,035 | V |
| compiled load | ownership: # must be referenced or trusted | 826 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 414 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 321 | V |
| compiled load | btf_prototype: Caller passes invalid args into func## ('<symbol>') | 214 | V |
| compiled load | other: pointer store: destination is not writable | 214 | V |

Raw:`results/wk-open-image-20261019T033119Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
