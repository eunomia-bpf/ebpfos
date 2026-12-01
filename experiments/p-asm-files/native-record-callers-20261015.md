# Generated native ABI caller codecs: diagnostic only

Four representative direct source calls are rewritten by one BTF-driven C codec generator: value structs, a two-register result, eight arguments, and a pointer plus value struct. All four verify as LLVM IR and compile to BPF. The standalone tool is retained for diagnosis; it is **not integrated into the production pipeline**. Matching primitive ABIs are excluded from this transformation.

| Group | Size | Advanced | Newly admitted | Differential |
|---|---:|---:|---:|---|
| Generated caller codecs | 4 PoC calls | 4 past source ABI/codegen | 0 | 0 BPF/native pairs |

Actual KVM on Linux 7.1.8 #6 / Clang 18.1.3, image SHA `9c1972c4742a8b4f2e92a19c6d75d3901785dcc3a90c7fbd6c82a2b35cdd71c7`: the first five loads reject -524 because this JIT cannot call bpf_throw with UNWINDER_GUESS. Replacing that escape with a plain call to the existing UD2 KOperation rejects all four loads -13, before instruction analysis: `KOperation btf_id 33313 cannot be called as a kernel function`. A KOperation declaration is not an ordinary native import. No compiled function executed; no loss claim is made against a module batch. The prior image-owned-frame differential result does not establish execution of these automatically rewritten callers.

This allocated record bridge has allocation, release and native-wrapper costs. It does not satisfy the maintainer's new plain-direct-call boundary requirement and is withheld from production. Matching ABI calls must retain the original native target; their instruction shape and isolated cost remain to be measured through the common replacement framework. SC retains checked indirect dispatch; P retains native ABI/bindings.

[Key cases](native-record-callers-20261015-cases.csv). Compressed raw: `results/p-native-record-callers-20261015/`, including both guests, verifier logs, build receipts and `caller-work.tar.gz` with scoped inputs, tools' source and replay results. Only selected PoC IR was archived; canonical image/BTF/IR were borrowed in place. No WK/full-image batch was run.
