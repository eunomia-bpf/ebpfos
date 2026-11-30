Archived from archive/experiments/kfifo-source-closure; canonical location: archive/experiments/kfifo-source-closure.
The original entry and historical links remain compatibility aliases.

# Unchanged Linux kfifo compiler diagnostic

`run.sh CANONICAL RESULTS [BUILD]` extracts six original closures from pinned
`linked-ir.bc`, runs the current C++ section and LLVM MC instruction passes,
and records extraction/lowering/BPF codegen outcomes independently for each
available backend. IR, plugins and objects stay under `.build/`; results hold
logs, hashes and artifact links. Only shared output writers are locked.

```sh
sh archive/experiments/kfifo-source-closure/run.sh \
  /workspaces/canonical/20261006-2d3e88d9f \
  results/kfifo-source-compiler-<run>
```

The old guest launcher rewrote BPF ELF sections after codegen and is removed.
Standalone fixture/oracle C bodies remain diagnostics; no kfifo ownership or
complete lifecycle admission is claimed. Missing bodies and compiler failures
remain visible. The lifter and section passes stay.

[Previous description](../../history/toolchain-before-end-state/kfifo-postcodegen/SOURCE-COMPILER.md)
and [earlier measurements](../../history/toolchain-before-end-state/kfifo-source-closure.md)
are historical; their guest recipes are not current instructions.
