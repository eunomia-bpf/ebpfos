# Pipe-write slice runtime pointer import, 2026-10-03

The existing U importer handled only integer-valued `runtime_const_ptr` patches
whose symbol began with a letter. This step handles pointer-valued patches and
ordinary C identifiers beginning with `_`. The generated table now classifies
five additional pointer forms in the pinned 999-function matching image:
`__filp_cache`, `__bfilp_cache`, `__names_cache`, `__dentry_cache`, and
`dentry_hashtable`. The rule loads the named native global as a pointer; it
does not substitute the compiler's placeholder immediate.

Clang/LLVM 18.1.3 built the pass. `opt -passes=u-machine-imports,verify`
changed `file_free`'s inline asm to `load ptr, ptr @__filp_cache`, and the
focused pipeline emitted BPF for `file_free`. On the slice, preflight advanced
`ksys_write`'s first stop from `file_free` to `raise_softirq`. The complete
same-image slice rerun yielded **4/16 BPF compiled and 3/16 stock-verifier
admitted**, unchanged from the prior complete run. The four-vCPU KVM guest
completed the loader batch. `file_free` itself failed at libbpf open because
its closure retains an unrelated `.data..read_mostly` external; the run does
not establish a guest binding for `__filp_cache`.

Raw focused compiler and guest output:
`results/m3-slice-runtime-20261003/focused/`.
Raw slice coverage, compiler logs, and guest log:
`results/m3-slice-runtime-20261003/slice/`.
These are standalone synthetic-entry loads, not composed BusyBox execution.
