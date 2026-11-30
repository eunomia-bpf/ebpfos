# Unchanged Linux kfifo compiler diagnostic

`run.sh CANONICAL RESULTS [BUILD]` extracts six original kfifo function
closures from `CANONICAL/linked-ir.bc` with LLVM, then runs the current C++
section-convention and LLVM MC instruction passes. It records extraction,
lowering and BPF codegen outcomes for LLVM 18 and 19 independently.

```sh
sh archive/experiments/kfifo-source-closure/run.sh \
  /workspaces/canonical/20261006-2d3e88d9f \
  results/kfifo-source-compiler-<run>
```

The plugin and bitcode build directory defaults to `.build/u-kfifo-source-probe`.
Only that shared output is locked. Generated IR, objects and plugins stay in
`.build/`; result directories hold artifact links, input hashes, status tables
and raw failure logs. No deleted Python frontend, textual rewrite or native import
binding supplies code. Missing source bodies and lowering/backend failures
remain recorded. Object emission alone is not complete closure admission.

`run-kvm.sh CANONICAL KERNEL_OUT RESULTS` retains the private ARRAY-map scalar
fixture and separate native scalar diagnostic. Its input is now the pinned
LTO directory, not a Kbuild saved-command directory. This recipe has host
build coverage after the replacement; no fresh execution is claimed here.
The original source/oracle fixture files remain.

The arena pointer adapter is removed; its failed admission is
[archived](../../docs/history/toolchain-before-end-state/kfifo-source-closure-pointer.md).
The [earlier compiler/scalar reports](../../docs/history/toolchain-before-end-state/kfifo-source-closure.md)
are history. Pointer ownership, general object construction and a complete
end-state kfifo closure remain unproven.
