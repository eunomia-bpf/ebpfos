**512 completed;412 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 56 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 35 | P |
| compile | types: checked NULL use: undefined pointer requires a defined source operand | 4 | V |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 3 | U |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 2 | V |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 73 | V |
| compiled load | other: # type=scalar expected=fp | 18 | V |
| compiled load | ownership: # must be referenced or trusted | 14 | U |
| compiled load | other: pointer store: destination is not writable | 12 | V |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 9 | V |
| compiled load | offset_bounds: math between percpu_untrusted_ptr_ pointer and register with unbounded min value is not al | 7 | V |

Raw:`results/wk-open-image-20261019T194106Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
