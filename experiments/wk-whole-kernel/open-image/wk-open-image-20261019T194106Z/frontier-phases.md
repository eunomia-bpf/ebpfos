**2,176 completed;1,320 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 440 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 248 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 117 | U |
| compile | types: checked NULL use: undefined pointer requires a defined source operand | 8 | V |
| compile | assembly: opcode=POP64r; memory instruction requires its lowering: POP64r | 7 | P |
| compile | assembly: opcode=MOV64rd; effect instruction requires its lowering: MOV64rd | 4 | P |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 150 | V |
| compiled load | ownership: # must be referenced or trusted | 49 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 35 | V |
| compiled load | other: # type=scalar expected=fp | 28 | V |
| compiled load | other: pointer store: destination is not writable | 22 | V |
| compiled load | offset_bounds: math between percpu_untrusted_ptr_ pointer and register with unbounded min value is not al | 21 | V |

Raw:`results/wk-open-image-20261019T194106Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
