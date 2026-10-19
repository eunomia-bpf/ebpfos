**4,032 completed;2,295 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 768 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 617 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 241 | U |
| compile | assembly: opcode=POP64r; memory instruction requires its lowering: POP64r | 21 | P |
| compile | types: checked NULL use: undefined pointer requires a defined source operand | 19 | V |
| compile | codegen: unsupported argument ABI | 18 | V |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 226 | V |
| compiled load | ownership: # must be referenced or trusted | 113 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 59 | V |
| compiled load | unresolved_symbol: unresolved extern or call binding | 51 | P |
| compiled load | other: pointer store: destination is not writable | 41 | V |
| compiled load | other: # type=scalar expected=fp | 36 | V |

Raw:`results/wk-open-image-20261019T194106Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
