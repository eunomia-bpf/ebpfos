**10,688 completed;5,862 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 2,752 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 1,124 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 681 | U |
| compile | codegen: unsupported argument ABI | 91 | V |
| compile | types: checked NULL use: undefined pointer requires a defined source operand | 34 | V |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 29 | V |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 524 | V |
| compiled load | ownership: # must be referenced or trusted | 402 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 199 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 187 | V |
| compiled load | other: pointer store: destination is not writable | 126 | V |
| compiled load | other: # type=scalar expected=fp | 121 | V |

Raw:`results/wk-open-image-20261019T194106Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
