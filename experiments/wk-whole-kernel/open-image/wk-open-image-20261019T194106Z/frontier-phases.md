**14,784 completed;8,421 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 3,615 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 1,448 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 881 | U |
| compile | codegen: unsupported argument ABI | 120 | V |
| compile | types: checked NULL use: undefined pointer requires a defined source operand | 115 | V |
| compile | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 38 | SC |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 946 | V |
| compiled load | ownership: # must be referenced or trusted | 670 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 324 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 276 | V |
| compiled load | other: pointer store: destination is not writable | 192 | V |
| compiled load | other: # type=scalar expected=fp | 182 | V |

Raw:`results/wk-open-image-20261019T194106Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
