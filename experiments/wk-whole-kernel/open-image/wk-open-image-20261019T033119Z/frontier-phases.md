**17,088 completed;9,447 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 4,516 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 1,635 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 976 | U |
| compile | codegen: unsupported argument ABI | 177 | V |
| compile | types: checked NULL use: undefined pointer requires a defined source operand | 134 | V |
| compile | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 46 | SC |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 1,010 | V |
| compiled load | ownership: # must be referenced or trusted | 748 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 404 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 307 | V |
| compiled load | other: # type=scalar expected=fp | 200 | V |
| compiled load | other: pointer store: destination is not writable | 200 | V |

Raw:`results/wk-open-image-20261019T033119Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
