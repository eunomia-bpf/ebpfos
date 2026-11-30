Archived from archive/experiments/kfifo-bsr-lowering; canonical location: archive/experiments/kfifo-bsr-lowering.
The original entry and historical links remain compatibility aliases.

# Generic x86 bit scan compiler diagnostic

The existing C++ LLVM MC lifter handles the observed BSR instruction.
`lower_bsr.py` and textual IR substitution are removed. `run.sh` consumes the
pinned LTO directory, keeps original and lifted source IR and records each
available backend outcome without assuming historical failures still occur.

```sh
sh archive/experiments/kfifo-bsr-lowering/run.sh \
  /workspaces/canonical/20261006-2d3e88d9f \
  results/kfifo-bsr-compiler-<run>
```

The frozen-loader BPF guest recipe is removed. Native-only source-versus-lifted
compiler oracle fixtures remain diagnostics; they provide no eBPF admission
or complete kfifo lifecycle credit.
[Previous description](../../history/toolchain-before-end-state/kfifo-postcodegen/BSR-COMPILER.md)
and [earlier measurements](../../history/toolchain-before-end-state/kfifo-bsr-lowering.md)
remain history. No new KVM result is claimed by the recipe removal.
