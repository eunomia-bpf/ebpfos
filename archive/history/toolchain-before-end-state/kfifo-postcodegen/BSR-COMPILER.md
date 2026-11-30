# Generic x86 bit scan compiler diagnostic

The observed kfifo BSR instruction is handled by the existing C++ LLVM MC
lifter. `lower_bsr.py` and its textual IR substitution are removed.
`run.sh CANONICAL RESULTS` uses the current kfifo source-closure compiler
probe, retaining both original source IR and lifted IR, and records each
LLVM 18/19 backend outcome without assuming historical failures still occur.
The legacy `ctlz.ll` filename names the C++ pass output only.

```sh
sh archive/experiments/kfifo-bsr-lowering/run.sh \
  /workspaces/canonical/20261006-2d3e88d9f \
  results/kfifo-bsr-compiler-<run>
```

The existing native/BPF fixture recipes accept the same pinned LTO directory
as their first argument. The native diagnostic's original arm uses original
source IR; the BPF arm uses the C++ lowering. This replacement has compiler
and host fixture build coverage, with no new verifier admission or KVM
execution claimed. Full pointer-bearing ownership and kfifo lifecycle
closures remain unproven.

[Historical substitution experiment and execution reports](../../docs/history/toolchain-before-end-state/kfifo-bsr-lowering.md)
are retained as history, not current closure evidence. The MC instruction
lifter and its existing differential controls stay.
