**5,632 completed;3,360 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 1,063 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 784 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 290 | U |
| compile | codegen: unsupported argument ABI | 27 | V |
| compile | assembly: opcode=POP64r; memory instruction requires its lowering: POP64r | 21 | P |
| compile | types: checked NULL use: undefined pointer requires a defined source operand | 20 | V |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 289 | V |
| compiled load | ownership: # must be referenced or trusted | 236 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 118 | V |
| compiled load | other: pointer store: destination is not writable | 91 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 67 | V |
| compiled load | other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 59 | V |

Raw:`results/wk-open-image-20261019T194106Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
